#!/usr/bin/env python3
"""Scan a Git checkout or folder for secrets with a pinned BetterLeaks.

Exit status: 0 clean, 1 findings, 2 incomplete or failed, 130 interrupted.
Only setup uses the network. Matched values are never printed.
"""
from __future__ import annotations

import argparse
import ctypes
import errno
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import re
import shlex
import shutil
import signal
import socket
import stat
import subprocess
import sys
import tarfile
import tempfile
import tomllib
import urllib.request
import zipfile

SKILL = "secret-scan"
# Keep the path as invoked: installed skills are links, and hooks need the link.
SCRIPT = Path(__file__).absolute()
RELEASE = Path(__file__).resolve().parents[1] / "assets/release.json"
CONFIG = f".mask/skill-config/{SKILL}/config.toml"
LEAK_EXIT = 10
HIDDEN = "[hidden]"
# File names the pinned scanner opens as archives. Matching a few more is harmless.
ARCHIVE_NAME = re.compile(rb"\.(?:7z|br|bz2|gz|lz|lz4|mz|rar|s2|sz|tar|tgz|xz|zip|zst|zz)(?:\.[^/]*)?$", re.I)
LFS_POINTER = re.compile(rb"version https://git-lfs\.github\.com/spec/v1\n"
                         rb"oid sha256:[0-9a-f]{64}\nsize [0-9]{1,20}\n")
# Never serialize the match, line, secret, commit message or author.
REPORT = ('{{range .}}{{dict "file" .File "rule" .RuleID "line" .StartLine "commit" .Commit '
          '"last" .EndLine "start" .StartColumn "end" .EndColumn | toJSON}}{{"\\n"}}{{end}}')
SANDBOX = ["/usr/bin/sandbox-exec", "-p", "(version 1)(allow default)(deny network*)"]


class ToolError(Exception):
    """A diagnostic safe to show: no child output or source content."""


def setup_hint():
    return f"Run: python3 {shlex.quote(str(SCRIPT))} setup"


# Processes and Git

def run(command, *, cwd=None, env=None, data=None, allowed=(0,)):
    try:
        process = subprocess.Popen(command, cwd=cwd, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, start_new_session=os.name == "posix")
    except OSError:
        raise ToolError("Cannot start a required program. Check Git and file permissions.") from None
    try:
        stdout, stderr = process.communicate(data)
    except BaseException:
        # Stop the scanner and its Git children before their inputs are deleted.
        if os.name == "posix":
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        else:
            process.kill()
        process.wait()
        raise
    if process.returncode not in allowed:
        raise ToolError(f"{Path(command[0]).name} failed. Its output is withheld in case it holds a secret. "
                        "Check that the repository and its objects are readable.")
    return subprocess.CompletedProcess(command, process.returncode, stdout, stderr)


def environment(home=None):
    # No scanner settings, credentials, Git command injection or lazy fetches.
    env = {k: os.environ[k] for k in ("PATH", "SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT") if k in os.environ}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_SYSTEM=os.devnull, GIT_CONFIG_GLOBAL=os.devnull,
               GIT_TERMINAL_PROMPT="0", GIT_NO_LAZY_FETCH="1", GIT_NO_REPLACE_OBJECTS="1",
               GIT_OPTIONAL_LOCKS="0", LC_ALL="C", NO_COLOR="1")
    if home:
        env.update(dict.fromkeys(("HOME", "XDG_CONFIG_HOME", "TMPDIR", "TMP", "TEMP"), str(home)))
    elif os.environ.get("GIT_INDEX_FILE"):
        # git commit -a supplies its prospective index here.
        env["GIT_INDEX_FILE"] = str(Path(os.environ["GIT_INDEX_FILE"]).absolute())
    return env


def git_command(repo, *args):
    executable = shutil.which("git")
    if not executable:
        raise ToolError("Git is required.")
    # The checkout's own Git config can name programs to run. Never start them.
    return [executable, "-C", str(repo), "-c", "protocol.allow=never", "-c", "core.fsmonitor=false",
            "-c", "core.hooksPath=" + os.devnull, "-c", "credential.helper=", *args]


def git(repo, *args, data=None, allowed=(0,)):
    return run(git_command(repo, *args), env=environment(), data=data, allowed=allowed)


def git_path(repo, *args):
    return Path(os.fsdecode(git(repo, "rev-parse", "--path-format=absolute", *args).stdout.rstrip(b"\n")))


# Pinned scanner

def pinned():
    manifest = json.loads(RELEASE.read_text(encoding="utf-8"))
    machine = platform.machine().lower()
    machine = {"aarch64": "arm64", "amd64": "x64", "x86_64": "x64"}.get(machine, machine)
    key = f"{platform.system().lower()}_{machine}"
    if key not in manifest["platforms"]:
        raise ToolError("No pinned BetterLeaks for this platform.")
    # One verified copy per user serves every checkout and worktree.
    cache = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    name = "betterleaks.exe" if platform.system() == "Windows" else "betterleaks"
    return manifest["version"], manifest["platforms"][key], cache / SKILL / manifest["version"] / key / name


def scanner():
    version, entry, binary = pinned()
    try:
        digest = hashlib.sha256(binary.read_bytes()).hexdigest()
    except OSError:
        raise ToolError(f"BetterLeaks {version} is not installed. {setup_hint()}") from None
    if digest != entry["binary_sha256"] or not os.access(binary, os.X_OK):
        raise ToolError(f"The installed BetterLeaks is not the pinned {version} program. {setup_hint()}")
    return binary


def setup():
    version, entry, binary = pinned()
    try:
        scanner()
        print(f"BetterLeaks {version} is already installed and matches its pin.")
        return 0
    except ToolError:
        pass
    url = f"https://github.com/betterleaks/betterleaks/releases/download/v{version}/{entry['asset']}"
    try:
        with urllib.request.urlopen(url, timeout=90) as response:
            package = response.read()
    except (OSError, ValueError):
        raise ToolError("The BetterLeaks download failed. Check network access and retry setup.") from None
    if hashlib.sha256(package).hexdigest() != entry["sha256"]:
        raise ToolError("The BetterLeaks download does not match its pinned SHA-256. Nothing was installed.")
    # Read the one program. Never extract archive paths or links.
    if entry["asset"].endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(package)) as archive:
            content = archive.read(binary.name)
    else:
        with tarfile.open(fileobj=io.BytesIO(package)) as archive:
            member = archive.extractfile(archive.getmember(binary.name))
            content = member.read() if member else b""
    if hashlib.sha256(content).hexdigest() != entry["binary_sha256"]:
        raise ToolError("The BetterLeaks program does not match its pinned SHA-256. Nothing was installed.")
    binary.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".install-", dir=binary.parent) as staging:
        staged = Path(staging) / binary.name
        staged.write_bytes(content)
        staged.chmod(0o700)
        staged.replace(binary)
    scanner()
    print(f"BetterLeaks {version} is installed and matches its pin.")
    return 0


def network_blocked():
    # Connecting a UDP socket sends nothing. A sandbox refuses it with EPERM.
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            probe.connect(("192.0.2.1", 9))
        except OSError as error:
            return error.errno in (errno.EPERM, errno.EACCES)
    return False


# Rules

def project_rules(repo):
    """Read project detectors and exact exceptions. Refuse anything broader."""
    path = repo / CONFIG
    if not path.exists():
        return [], []

    def check(condition, message):
        if not condition:
            raise ToolError(f"{CONFIG}: {message}")

    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
        raise ToolError(f"{CONFIG} is not readable TOML.") from None
    check(set(data) <= {"rules", "allowlists"}, "only rules and allowlists are supported.")

    def exceptions(items, where):
        check(isinstance(items, list) and all(isinstance(item, dict) for item in items), "allowlists must be tables.")
        for item in items:
            expected = {"description", "condition", "regexTarget", "paths", "regexes"}
            expected |= {"targetRules"} if where == "top" else set()
            check(set(item) == expected and item["condition"] == "AND" and item["regexTarget"] == "secret"
                  and item["description"] and isinstance(item["description"], str),
                  'each allowlist needs description, condition = "AND", regexTarget = "secret", paths and regexes'
                  + (", plus targetRules at the top level." if where == "top" else "."))
            for key in sorted(expected & {"paths", "regexes", "targetRules"}):
                values = item[key]
                check(isinstance(values, list) and values and all(isinstance(v, str) and v for v in values),
                      f"{key} must list at least one string.")
                check(key == "targetRules" or all(re.fullmatch(r"\^.+(?<!\\)\$", v) for v in values),
                      f"every entry in {key} must start with ^ and end with $.")
        return items

    rules = data.get("rules", [])
    check(isinstance(rules, list) and all(isinstance(rule, dict) for rule in rules), "rules must be tables.")
    for rule in rules:
        check(isinstance(rule.get("id"), str), "every rule needs an id.")
        exceptions(rule.get("allowlists", []), "rule")
        if set(rule) != {"id", "allowlists"}:
            check(set(rule) <= {"id", "description", "regex", "keywords", "secretGroup", "entropy", "filter",
                                "allowlists"}
                  and isinstance(rule.get("regex"), str) and rule["id"].startswith("local-"),
                  'a new detector needs a regex and an id starting with "local-". '
                  "A default detector can only gain allowlists.")
    return rules, exceptions(data.get("allowlists", []), "top")


def toml(value):
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, dict):
        return "{" + ", ".join(f"{json.dumps(k)} = {toml(v)}" for k, v in value.items()) + "}"
    if isinstance(value, list):
        return "[" + ", ".join(map(toml, value)) + "]"
    return json.dumps(value, ensure_ascii=False).replace("\x7f", "\\u007f")


def policy(rules, allowlists, prefix):
    """Default detectors plus project rules, with paths as this pass reports them.

    A prefix of None drops every exception.
    """
    def located(items):
        return [] if prefix is None else [
            dict(item, paths=[f"^{prefix}(?:{path[1:-1]})$" for path in item["paths"]]) for item in items]

    adjusted = [dict(rule, allowlists=located(rule["allowlists"])) if "allowlists" in rule else rule for rule in rules]
    # The default path filter would skip tests, docs and lockfiles.
    return (f'title = "{SKILL}"\nprefilter = "false"\nrules = {toml(adjusted)}\n'
            f"allowlists = {toml(located(allowlists))}\n\n[extend]\nuseDefault = true\n")


# Scanner runs

def read_log(stderr):
    """Return unreadable inputs, inputs skipped as binary and the bytes read.

    The scanner exits 0 after skipping an input. A warning marks an unreadable
    file or damaged archive, and only a debug message marks a file that starts
    like a program, document or database. None is an input it did not name.
    """
    unread, binary, totals = [], [], []
    for line in stderr.splitlines():
        total = re.match(rb"\S+ INF scanned ~(\d+) bytes \(", line)
        if total:
            totals.append(int(total[1]))
        skipped = binary if re.match(rb"\S+ DBG skipping binary file ", line) else unread
        if skipped is unread and (re.match(rb"\S+ (?:INF|DBG) ", line)
                                  or re.fullmatch(rb"\S+ WRN leaks found: \d+", line)):
            continue
        if skipped is unread and not re.match(rb"\S+ WRN ", line):
            raise ToolError("BetterLeaks reported an error. Its output is withheld in case it holds a secret.")
        match = re.search(rb' path=("(?:[^"\\]|\\.)*"|[^\s"]+)$', line)
        try:
            path = match[1].decode() if match else None
            skipped.append(json.loads(path) if path and path.startswith('"') else path)
        except ValueError:
            skipped.append(None)
    if len(totals) != 1:
        raise ToolError("BetterLeaks did not report that it finished, so this is not a pass.")
    return unread, binary, totals[0]


def inspect(binary, scratch, command, rules):
    (scratch / "policy.toml").write_text(rules, encoding="utf-8")
    (scratch / "report.tmpl").write_text(REPORT, encoding="utf-8")
    (scratch / "empty.ignore").touch()
    sandbox = SANDBOX if sys.platform == "darwin" and not network_blocked() else []
    result = run([*sandbox, str(binary), *command, "--config", "policy.toml", "--gitleaks-ignore-path", "empty.ignore",
                  "--ignore-gitleaks-allow", "--validation=false", "--redact=100", "--max-decode-depth=5",
                  "--max-archive-depth=8", "--max-target-megabytes=0", "--report-format=template",
                  "--report-template", "report.tmpl", "--report-path=-", f"--exit-code={LEAK_EXIT}",
                  "--no-banner", "--no-color", "--log-level=debug"],
                 cwd=scratch, env=environment(scratch), allowed=(0, 1, 71, LEAK_EXIT))
    if sandbox and result.returncode == 71:
        raise ToolError("macOS refused to block the scanner's network access, so nothing was scanned. This happens "
                        "inside another sandbox that allows the network. Run the scan outside it.")
    if result.returncode not in (0, LEAK_EXIT):
        raise ToolError("BetterLeaks could not finish. Its output is withheld in case it holds a secret.")
    unread, skipped, size = read_log(result.stderr)
    findings = [json.loads(line) for line in result.stdout.splitlines()]
    if bool(findings) != (result.returncode == LEAK_EXIT):
        raise ToolError("BetterLeaks gave an inconsistent report.")
    return findings, unread, skipped, size


def is_real_pdf(path):
    """Tell a PDF from text that starts like one. Its compressed data only gives false findings."""
    data = path.read_bytes()
    if not data.startswith(b"%PDF"):
        return False
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return True
    return b"\0" in data


def inspect_folder(binary, scratch, top, rules, prefix):
    """Scan a folder, then scan again the files skipped for how they start.

    A blank first line stops a file from looking like a program or database.
    Returns the PDFs left out as well.
    """
    findings, unread, skipped, size = inspect(binary, scratch, ["dir", top], rules(prefix))
    whole = [path for path in skipped if path and (scratch / path).is_file()]
    pdfs = [path for path in whole if is_real_pdf(scratch / path)]
    again = sorted(set(whole) - set(pdfs))
    if again:
        for path in again:
            target = scratch / "again" / path
            target.parent.mkdir(parents=True, exist_ok=True)
            with (scratch / path).open("rb") as source, target.open("xb") as output:
                output.write(b"\n")
                shutil.copyfileobj(source, output)
        found, failed, still, added = inspect(binary, scratch, ["dir", "again"], rules("again/" + prefix))
        for item in found:
            item.update(file=item["file"][len("again/"):], line=max(item["line"] - 1, 1), last=max(item["last"] - 1, 1))
        findings += found
        unread += [path and path[len("again/"):] for path in failed + still]
        size += added - len(again)
        shutil.rmtree(scratch / "again")
    return findings, unread, pdfs, len(skipped) - len(whole), size


def printable_names(binary, scratch, names, rules):
    """Map each name to a copy with any secret in it hidden."""
    texts = {name: os.fsencode(name) for name in names}
    remaining = sorted(names)
    folder = scratch / "names"
    folder.mkdir()
    for _ in range(4):
        if not remaining:
            break
        # A blank line before each name lets the scanner split its input only
        # between names, and stops the first one from looking like a binary file.
        (folder / "names").write_bytes(b"".join(b"\n" + re.sub(rb"[\r\n]", b" ", texts[n]) + b"\n" for n in remaining))
        found, unread, skipped, _ = inspect(binary, scratch, ["dir", "names"], rules)
        if unread or skipped:
            raise ToolError("File names could not be checked for secrets, so the report is withheld.")
        spans = {}
        for item in found:
            spans.setdefault(remaining[(item["line"] - 1) // 2], []).append((item["start"] - 1, item["end"]))
        for name, places in spans.items():
            text, shown, position = texts[name], b"", 0
            for start, end in sorted(places):
                if not 0 <= start < end <= len(text):
                    raise ToolError("A secret in a file name could not be located, so the report is withheld.")
                if end > position:
                    if start >= position:
                        shown += text[position:start] + HIDDEN.encode()
                    position = end
            texts[name] = shown + text[position:]
        remaining = sorted(spans)
    texts.update(dict.fromkeys(remaining, HIDDEN.encode()))
    return {name: os.fsdecode(text) for name, text in texts.items()}


# Inputs

def index_entries(repo):
    entries = []
    for record in git(repo, "ls-files", "--stage", "-z").stdout.split(b"\0"):
        if record:
            metadata, name = record.split(b"\t", 1)
            mode, oid, stage = metadata.split()
            if stage != b"0":
                raise ToolError("Resolve the merge conflict and stage the result before scanning.")
            entries.append((mode, oid, name))
    return entries


def folder_entries(root):
    entries = []
    def failed(error):
        raise error
    for parent, directories, files in os.walk(root, onerror=failed):
        links = [name for name in directories if (Path(parent) / name).is_symlink()]
        entries += [(b"", None, os.fsencode((Path(parent) / name).relative_to(root).as_posix()))
                    for name in files + links]
    return sorted(entries, key=lambda entry: entry[2])


def checked_path(root, name):
    parts = os.fsdecode(name).split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise ToolError("Unsupported path in the scan input.")
    return root.joinpath(*parts)


def copy_objects(repo, entries, destination):
    process = subprocess.Popen(git_command(repo, "cat-file", "--batch"), env=environment(),
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        for _, oid, name in entries:
            process.stdin.write(oid + b"\n")
            process.stdin.flush()
            header = process.stdout.readline().split()
            if len(header) != 3 or header[:2] != [oid, b"blob"]:
                raise ToolError("A Git object is missing locally. Nothing was fetched.")
            path = checked_path(destination, name)
            path.parent.mkdir(parents=True, exist_ok=True)
            remaining = int(header[2])
            with path.open("xb") as output:
                while remaining:
                    block = process.stdout.read(min(remaining, 1024 * 1024))
                    if not block:
                        raise ToolError("Git stopped before a complete object was read.")
                    output.write(block)
                    remaining -= len(block)
            if process.stdout.read(1) != b"\n":
                raise ToolError("Git returned an invalid object stream.")
        process.stdin.close()
        if process.wait():
            raise ToolError("Git could not read the local objects.")
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
        process.stdout.close()
        if not process.stdin.closed:
            process.stdin.close()


def copy_files(root, entries, destination):
    # APFS clones are private copies that take no extra disk space.
    clone = getattr(ctypes.CDLL(None, use_errno=True), "fclonefileat", None) if sys.platform == "darwin" else None
    if clone:
        clone.argtypes = (ctypes.c_int, ctypes.c_int, ctypes.c_char_p, ctypes.c_int)
        clone.restype = ctypes.c_int
    missing = 0
    for _, _, name in entries:
        source, target = checked_path(root, name), checked_path(destination, name)
        if any(parent.is_symlink() for parent in source.parents if parent != root and root in parent.parents):
            raise ToolError("A tracked folder was replaced by a link. Restore it before scanning.")
        try:
            mode = source.lstat().st_mode
        except (FileNotFoundError, NotADirectoryError):
            missing += 1
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        if stat.S_ISLNK(mode):
            target.write_bytes(os.fsencode(os.readlink(source)))
        elif not stat.S_ISREG(mode):
            raise ToolError("A path is not a regular file or link.")
        else:
            with os.fdopen(os.open(source, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)), "rb") as incoming:
                if clone:
                    parent = os.open(target.parent, os.O_RDONLY)
                    try:
                        copied = clone(incoming.fileno(), parent, os.fsencode(target.name), 0) == 0
                        error = ctypes.get_errno()
                    finally:
                        os.close(parent)
                    if copied:
                        target.chmod(0o600)
                        continue
                    if error not in (errno.ENOTSUP, errno.EXDEV):
                        raise OSError(error, "clone failed")
                with target.open("xb") as output:
                    shutil.copyfileobj(incoming, output)
    return missing


def history_view(repo, destination):
    """Borrow local objects without the repository's config, hooks or attributes."""
    object_format = git(repo, "rev-parse", "--show-object-format").stdout.strip().decode("ascii")
    git(destination.parent, "init", "--quiet", "--bare", "--template=",
        "--object-format=" + object_format, str(destination))
    objects = os.fsencode(git_path(repo, "--git-path", "objects"))
    if b"\n" in objects:
        raise ToolError("The Git object folder's path contains a newline.")
    (destination / "objects/info/alternates").write_bytes(objects + b"\n")
    updates = git(repo, "for-each-ref", "--format=update %(refname) %(objectname)").stdout
    head = git(repo, "rev-parse", "--verify", "HEAD", allowed=(0, 128))
    if not head.returncode:
        updates += b"update refs/secret-scan-head " + head.stdout  # HEAD can be detached.
    shallow = git_path(repo, "--git-path", "shallow")
    cut = shallow.is_file() and bool(shallow.read_bytes())
    if cut:
        (destination / "shallow").write_bytes(shallow.read_bytes())
    if updates:
        git(destination, "update-ref", "--stdin", data=updates)
    return bool(updates), cut


def history_archives(view, destination):
    """Copy every archive-named file version out of history, once each.

    The history scan reads diffs as text, so it never opens an archive. Returns
    the commit that added each numbered copy.
    """
    listing = git(view, "log", "--all", "--full-history", "--root", "-m", "--raw",
                  "--no-renames", "--no-abbrev", "-z", "--format=%H").stdout
    commits, commit, fields = {}, "", iter(listing.split(b"\0"))
    for field in fields:
        field = field.lstrip(b"\n")
        if field.startswith(b":"):
            _, file_mode, _, oid, _ = field.split()
            name = next(fields)
            if file_mode.startswith(b"100") and ARCHIVE_NAME.search(name):
                commits[oid, name] = commit  # Newest first, so the oldest commit stays.
        elif field:
            commit = field.decode("ascii")
    copy_objects(view, [(None, oid, str(number).encode() + b"/" + name)
                        for number, (oid, name) in enumerate(commits)], destination)
    return list(commits.values())


def folder_size(root):
    return sum((Path(parent) / name).lstat().st_size for parent, _, names in os.walk(root) for name in names)


def is_lfs_pointer(path):
    try:
        with path.open("rb") as stream:
            return LFS_POINTER.fullmatch(stream.read(256)) is not None
    except OSError:
        return False


# Commands

def scan(repo, mode, folder=None):
    binary = scanner()
    rules, allowlists = project_rules(repo)
    notes, incomplete = [], []
    with tempfile.TemporaryDirectory(prefix=f"{SKILL}-") as name:
        scratch = Path(name).resolve()
        # Inputs sit below a parent, so an ignore or config file is only content.
        passes = []
        if mode == "history":
            available, cut = history_view(repo, scratch / "history")
            if cut:
                incomplete.append("history is shallow")
            if available:
                passes.append((["git", str(scratch / "history"), "--log-opts=--all --full-history --root -m --text "
                                "--no-renames --no-ext-diff --no-textconv --no-color"], ""))
                commits = history_archives(scratch / "history", scratch / "archives")
                if commits:
                    notes.append(f"{len(commits)} archive versions opened")
                    passes.append((["dir", "archives"], "archives/[0-9]+/"))
            summary = "history"
        else:
            entries = folder_entries(folder) if folder else index_entries(repo)
            if mode == "staged":
                changed = set(git(repo, "diff", "--cached", "--name-only", "--no-renames", "--no-ext-diff",
                                  "--no-textconv", "--diff-filter=ACMT", "-z").stdout.split(b"\0"))
                entries = [entry for entry in entries if entry[2] in changed]
            submodules = sum(entry[0] == b"160000" for entry in entries)
            if submodules:
                notes.append(f"{submodules} submodules not scanned; scan each one separately")
            entries = [entry for entry in entries if entry[0] != b"160000"]
            # The scanner counts an archive as its contents, so keep archives apart:
            # then it must report every byte of the other files.
            groups = {"input": [], "packed": []}
            for entry in entries:
                groups["packed" if ARCHIVE_NAME.search(entry[2]) else "input"].append(entry)
            missing = 0
            for top, group in groups.items():
                if group or top == "input":
                    files = scratch / top / "files"
                    files.mkdir(parents=True)
                    if mode == "staged":
                        copy_objects(repo, group, files)
                    else:
                        missing += copy_files(folder or repo, group, files)
                    passes.append((["dir", top], top + "/files/"))
            if missing:
                incomplete.append(f"{missing} tracked files are missing from disk")
            summary = f"{len(entries)} {mode} files"

        findings, unread, pointers, pdfs, closed = [], [], 0, 0, 0
        for command, prefix in passes:
            if command[0] == "dir":
                found, skipped, left, inner, size = inspect_folder(
                    binary, scratch, command[1], lambda place: policy(rules, allowlists, place), prefix)
                pdfs += len(left)
                closed += inner
            else:
                found, skipped, _, size = inspect(binary, scratch, command, policy(rules, allowlists, prefix))
            # An LFS pointer named like an archive holds nothing but its digest.
            exempt = {path for path in skipped if path and is_lfs_pointer(scratch / path)}
            pointers += len(exempt)

            def original(path):
                path = path.replace("\\", "/") if os.name == "nt" else path
                match = re.match(prefix, path)
                if not match:
                    raise ToolError("BetterLeaks reported an unexpected path.")
                commit = commits[int(path.split("/", 2)[1])] if command[1] == "archives" else None
                return path[match.end():], commit

            for item in found:
                path, commit = original(item["file"])
                row = {"file": path, "line": item["line"], "rule": item["rule"]}
                if mode == "history":
                    row["commit"] = commit or item["commit"]
                if item["last"] > item["line"]:
                    row["last_line"] = item["last"]
                if commit is None or row not in findings:
                    findings.append(row)
            unread += [path and original(path)[0] for path in skipped if path not in exempt]
            if command == ["dir", "input"] and not skipped:
                expected = folder_size(scratch / "input") - sum((scratch / path).stat().st_size for path in left)
                if size != expected:
                    incomplete.append(f"the scanner read {size} of {expected} bytes")
        if pdfs:
            notes.append(f"{pdfs} PDF files not read")
        if closed:
            notes.append(f"{closed} program, document or database files inside archives not read")
        if pointers:
            notes.append(f"{pointers} Git LFS pointers not followed")

        names = {row["file"] for row in findings} | {path for path in unread if path}
        shown = printable_names(binary, scratch, names, policy(rules, allowlists, None)) if names else {}
    for row in sorted(findings, key=lambda row: (row["file"], row["line"], row["rule"], row.get("commit", ""))):
        print(json.dumps(dict(row, file=shown[row["file"]])))
    if unread:
        paths = sorted({json.dumps(shown[path]) for path in unread if path})
        incomplete.append(f"{len(unread)} inputs could not be read"
                          + (": " + ", ".join(paths[:20]) if paths else ""))
    for note in notes:
        print(f"{SKILL}: {note}.")
    for reason in incomplete:
        print(f"{SKILL}: INCOMPLETE, {reason}.")
    print(f"{SKILL}: {len(findings)} findings in {summary}.")
    return 2 if incomplete else 1 if findings else 0


def manage_hook(repo, action):
    try:
        script = '"$root"/' + shlex.quote(SCRIPT.relative_to(repo).as_posix())
    except ValueError:
        script = shlex.quote(str(SCRIPT))
    # Worktrees share one hook. A checkout that never selected this skill is left
    # alone; one that declares it but lacks it is stopped.
    hook = f"""#!/bin/sh
# {SKILL} skill pre-commit hook v1
root=$(git rev-parse --show-toplevel) || exit 2
scan={script}
if [ ! -f "$scan" ]; then
    grep -q '"id": *"{SKILL}"' "$root/.mask.json" 2>/dev/null || exit 0
    echo '{SKILL} is declared here but not installed. Run mask register, then commit again.' >&2
    exit 2
fi
exec python3 -B "$scan" --repo "$root" staged
""".encode()
    configured = subprocess.run(["git", "-C", str(repo), "config", "--get-all", "core.hooksPath"], capture_output=True)
    if configured.returncode != 1:
        raise ToolError(f"This checkout has its own core.hooksPath. Add this line to its pre-commit hook: python3 -B "
                        f"{script} --repo \"$root\" staged || exit $?")
    path = git_path(repo, "--git-common-dir") / "hooks/pre-commit"
    exists = path.is_symlink() or path.exists()
    if exists and (path.is_symlink() or not path.is_file() or path.read_bytes() != hook):
        raise ToolError("A different pre-commit hook is installed. It was left unchanged.")
    if action == "install-hook":
        scanner()
        project_rules(repo)
        if not exists:
            path.parent.mkdir(exist_ok=True)
            with path.open("xb") as output:
                os.chmod(path, 0o700)
                output.write(hook)
        print(f"{SKILL}: pre-commit hook installed for every worktree of this repository.")
    else:
        if exists:
            path.unlink()
        print(f"{SKILL}: pre-commit hook removed.")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo", type=Path, default=Path("."), help="checkout to use (default: current folder)")
    parser.add_argument("command", choices=("setup", "staged", "tracked", "history", "all", "folder",
                                            "install-hook", "remove-hook"),
                        help="all is tracked, then history; folder scans PATH with this checkout's rules")
    parser.add_argument("path", nargs="?", type=Path, metavar="PATH", help="for folder only")
    args = parser.parse_args()
    if (args.command == "folder") != (args.path is not None):
        parser.error("folder needs a PATH, and no other command takes one.")
    if os.environ.get("CI") or os.environ.get("GITHUB_ACTIONS"):
        raise ToolError("Refusing to run in hosted CI, where logs would show where secrets are.")
    if args.command == "setup":
        return setup()
    repo = git_path(args.repo, "--show-toplevel").resolve()
    if args.command.endswith("-hook"):
        return manage_hook(repo, args.command)
    if args.command == "folder":
        if not args.path.is_dir():
            raise ToolError("PATH is not a folder.")
        return scan(repo, "folder", args.path.resolve())
    return max(scan(repo, mode) for mode in (("tracked", "history") if args.command == "all" else (args.command,)))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except ToolError as error:
        print(f"{SKILL}: {error}", file=sys.stderr)
        sys.exit(2)
    except (OSError, ValueError, KeyError, TypeError, IndexError, tarfile.TarError, zipfile.BadZipFile):
        print(f"{SKILL}: a local file or setting could not be read. Details are withheld in case they hold a secret.",
              file=sys.stderr)
        sys.exit(2)
    except KeyboardInterrupt:
        print(f"{SKILL}: interrupted. This is not a pass.", file=sys.stderr)
        sys.exit(130)
