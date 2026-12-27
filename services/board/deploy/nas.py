#!/usr/bin/env python3
"""Set up, inspect and exercise the board service on the host that runs it.

Run by the owner with sudo, because Docker needs it. Python 3.8 or newer, nothing else.
Prints no key, token, login address or container log.
"""
import argparse
import getpass
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
ENV = ROOT / ".env"
RACE, OTHER = "board-race", "board-race-other"
DRILL_BACKUP = "/backups/drill.sqlite"
DAILY = re.compile(r"board-\d{4}-\d{2}-\d{2}\.sqlite")
REQUEST = re.compile(r"[a-f0-9]{32}\.json")


class Stop(RuntimeError):
    pass


def docker():
    found = shutil.which("docker") or "/usr/local/bin/docker"
    if not Path(found).exists():
        raise Stop("Docker was not found.")
    return found


def run(*args, data=None, required=True, timeout=900):
    result = subprocess.run([str(a) for a in args], cwd=str(ROOT), input=data, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, timeout=timeout, universal_newlines=True)
    if required and result.returncode:
        raise Stop("{} failed: {}".format(" ".join(map(str, args[1:4])), result.stderr.strip()[-600:]))
    return result


def compose(*args, **options):
    return run(docker(), "compose", *args, **options)


def board(*args, **options):
    return compose("exec", "-T", "board", "python", "-m", "board_service", "--data", "/data", *args, **options)


def confirm(question):
    if input(question + " Type yes to continue: ").strip() != "yes":
        raise Stop("Stopped. Nothing further was changed.")


def write_env(**values):
    """Replace the private settings file. Its owner stays the same, so the owner can read it back."""
    current = {}
    if ENV.exists():
        current = dict(line.split("=", 1) for line in ENV.read_text().splitlines() if "=" in line)
    current.update(values)
    partial = ENV.with_name(".env.partial")
    if partial.exists():
        partial.unlink()
    with os.fdopen(os.open(str(partial), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as stream:
        stream.write("".join("{}={}\n".format(k, v) for k, v in sorted(current.items())))
    if os.geteuid() == 0:
        owner = ROOT.stat()
        os.chown(str(partial), owner.st_uid, owner.st_gid)
    # Some NAS systems add inherited access lists to new files. An explicit mode removes them.
    os.chmod(str(partial), 0o600)
    os.replace(str(partial), str(ENV))


def node():
    result = compose("exec", "-T", "tailscale", "tailscale", "status", "--json", required=False)
    try:
        return json.loads(result.stdout)
    except ValueError:
        return {}


def wait(what, check, seconds=120):
    deadline = time.time() + seconds
    while time.time() < deadline:
        if check():
            return
        time.sleep(2)
    raise Stop("Timed out waiting for " + what + ".")


def healthy():
    return board_get("/healthz").returncode == 0


def board_get(path):
    code = "import sys, urllib.request; sys.stdout.write(urllib.request.urlopen('http://127.0.0.1:8080{}', timeout=5).read().decode())".format(path)
    return compose("exec", "-T", "board", "python", "-c", code, required=False)


def running():
    return node().get("BackendState") == "Running"


def need_tun(device=Path("/dev/net/tun")):
    if not device.exists():
        confirm("The TUN device is missing. Load the kernel's own tun module until the next restart?")
        run("/usr/sbin/modprobe", "tun", required=False)
        if not device.exists() and Path("/lib/modules/tun.ko").is_file():
            run("/usr/sbin/insmod", "/lib/modules/tun.ko", required=False)
    if not device.exists() or not stat.S_ISCHR(device.stat().st_mode):
        raise Stop("No usable TUN device, so Tailscale cannot start.")


def setup(args):
    wanted = json.loads(args.machines.read_text())
    if run(docker(), "info", required=False).returncode:
        raise Stop("Docker refused. Run this with sudo.")
    need_tun()
    print("This starts the board service in {} and registers:".format(ROOT))
    for project in wanted["projects"]:
        print("  project " + project)
    for machine in wanted["machines"]:
        print("  machine {} for {}".format(machine["name"], ", ".join(machine["projects"])))
    print("It publishes no port and holds no repository key.")
    confirm("Do your Tailscale access rules let only your own devices reach this node, on TCP 443, with no Funnel?")
    print("Building the image here. This can take a few minutes.", flush=True)
    write_env()
    compose("build", "board")
    if not running():
        compose("up", "-d")
        # Give a node that has logged in before a chance to come back without a key.
        for _ in range(5):
            if running():
                break
            time.sleep(2)
    if not running():
        key = getpass.getpass("Tailscale auth key (hidden): ").strip()
        if not re.fullmatch(r"tskey-auth-[A-Za-z0-9_-]+", key):
            raise Stop("That is not a Tailscale auth key.")
        try:
            write_env(TS_AUTHKEY=key, TS_EXTRA_ARGS="--advertise-tags=" + args.tag if args.tag else "")
            del key
            compose("up", "-d", "--force-recreate")
            wait("the Tailscale login", running)
        finally:
            write_env(TS_AUTHKEY="")
        print("Logged in. The key has been removed from the settings.", flush=True)
    # Also replaces containers that still carry the key, or an older image.
    compose("up", "-d", "--force-recreate")
    wait("Tailscale", running)
    wait("the service", healthy)
    registered = json.loads(board("register", data=json.dumps(wanted)).stdout)
    print("Registered: " + json.dumps(registered))
    status(args)


def newest(names):
    """The latest daily backup. A race's own copy does not count as one."""
    return max(filter(DAILY.fullmatch, names), default=None)


def status(args):
    problems = []
    for service in ("tailscale", "board"):
        container = compose("ps", "-q", service).stdout.strip()
        facts = json.loads(run(docker(), "inspect", container).stdout)[0] if container else None
        if not facts or not facts["State"]["Running"]:
            problems.append(service + " is not running")
            continue
        if any((facts["NetworkSettings"].get("Ports") or {}).values()) or facts["HostConfig"].get("PortBindings"):
            problems.append(service + " publishes a port")
        if any(v.startswith("TS_AUTHKEY=") and v != "TS_AUTHKEY=" for v in facts["Config"]["Env"]):
            problems.append(service + " still holds the auth key")
    if not running():
        problems.append("Tailscale is not connected")
    if not healthy():
        problems.append("the service does not answer")
    serve = compose("exec", "-T", "tailscale", "tailscale", "serve", "status", "--json", required=False).stdout
    try:
        served = json.loads(serve)
    except ValueError:
        served = {}
    if any(served.get("AllowFunnel", {}).values()):
        problems.append("Funnel is on")
    targets = [h.get("Proxy") for site in served.get("Web", {}).values() for h in site["Handlers"].values()]
    if targets != ["http://127.0.0.1:8080"] or list(served.get("TCP", {})) != ["443"]:
        problems.append("Serve is not exactly HTTPS to the service")
    latest = newest(compose("exec", "-T", "board", "ls", "/backups", required=False).stdout.split())
    if not latest:
        problems.append("there is no backup yet")
    name = node().get("Self", {}).get("DNSName", "").rstrip(".")
    print(json.dumps(dict(address="https://" + name if name else None, latest_backup=latest,
                          problems=problems)))
    if problems:
        raise Stop("The service needs attention.")


def only_the_race_project():
    registered = json.loads(board("register", data='{"projects":[],"machines":[]}').stdout)
    if registered["projects"] != [RACE, OTHER]:
        raise Stop("Real projects are registered. This step is only for the race project.")


def go_back(backup):
    compose("stop", "board")
    try:
        return run(docker(), "run", "--rm", "--network", "none", "-v", "shadow-board_data:/data",
                   "-v", "shadow-board_backups:/backups", "shadow-board:local", "restore-backup", backup).stdout
    finally:
        compose("up", "-d", "board")


def restore_backup(args):
    if not DAILY.fullmatch(args.name):
        raise Stop("Name one of the daily backups, such as board-2027-01-31.sqlite.")
    confirm("This goes back to {} and closes every project until its machines have sent their receipts.".format(args.name))
    print(go_back("/backups/" + args.name).strip())
    wait("the service", healthy)
    print("Next: board_client.py recover on every machine, then: nas.py admin finish-restore PROJECT")


def admin(args):
    result = board(*args.arguments, required=False)
    print((result.stdout + result.stderr).strip())
    if result.returncode:
        raise Stop("That did not work.")


def perform(action):
    """The only things a drill can do. Each is fixed; a request can name one and nothing else."""
    if action == "restart":
        # No grace period: requests in progress are cut off, as in a crash.
        compose("restart", "-t", "0", "board")
    elif action == "backup":
        only_the_race_project()
        compose("exec", "-T", "board", "rm", "-f", DRILL_BACKUP)
        board("backup", DRILL_BACKUP)
    elif action == "restore-backup":
        only_the_race_project()
        go_back(DRILL_BACKUP)
    elif action == "finish-restore":
        only_the_race_project()
        return json.loads(board("finish-restore", RACE).stdout)
    elif action == "revoke":
        board("revoke", "race-revoked")
    elif action == "stop":
        compose("exec", "-T", "board", "rm", "-f", DRILL_BACKUP)
    else:
        raise Stop("unknown action")
    if action != "stop":
        wait("the service", healthy)
    return {}


def answer(path, value):
    """The request folder belongs to an ordinary user, so never follow or replace what is there."""
    handle = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o644)
    with os.fdopen(handle, "w") as stream:
        # The race reads this as that ordinary user, and this program's umask would forbid it.
        if hasattr(os, "fchmod"):
            os.fchmod(stream.fileno(), 0o644)
        json.dump(value, stream)


def drill(args):
    print("Restarting and restoring the race project when the race asks. It ends by itself, or press Ctrl-C.", flush=True)
    deadline = time.time() + args.minutes * 60
    while time.time() < deadline:
        for path in sorted(args.requests.iterdir()):
            done = path.with_suffix(".done")
            if not REQUEST.fullmatch(path.name) or path.is_symlink() or done.exists():
                continue
            action = json.loads(path.read_text()[:1000]).get("action")
            try:
                value = dict(ok=True, result=perform(action))
            except (Stop, ValueError, subprocess.SubprocessError) as error:
                value = dict(ok=False, error=str(error))
            print("{}: {}".format(action, "done" if value["ok"] else value["error"]), flush=True)
            answer(done, value)
            if action == "stop":
                return
        time.sleep(0.2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    first = commands.add_parser("setup", help="build, log in once, start, and register machines. Safe to repeat")
    first.add_argument("machines", type=Path)
    first.add_argument("--tag", default="tag:shadow-board", help="the auth key's tag; empty for an untagged key")
    commands.add_parser("status", help="check that nothing is exposed and a backup exists")
    back = commands.add_parser("restore-backup", help="go back to one daily backup")
    back.add_argument("name")
    passing = commands.add_parser("admin", help="run a service command, such as: admin revoke laptop")
    passing.add_argument("arguments", nargs="+")
    exercise = commands.add_parser("drill", help="carry out the restarts and restores the race tests ask for")
    exercise.add_argument("requests", type=Path)
    exercise.add_argument("--minutes", type=int, default=60)
    args = parser.parse_args()
    os.umask(0o077)
    try:
        {"setup": setup, "status": status, "drill": drill, "admin": admin, "restore-backup": restore_backup}[args.command](args)
    except (Stop, OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        print("board setup: {}".format(error), file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Stopped.")
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
