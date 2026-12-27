"""Run the service or administer it: python -m board_service --data DIRECTORY COMMAND."""
import argparse
import os
from pathlib import Path
import sqlite3
import sys

from .rules import Invalid
from .server import Server
from .store import Store


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True, help="private directory for the database")
    commands = parser.add_subparsers(dest="command", required=True)
    serve = commands.add_parser("serve", help="listen on loopback until stopped")
    serve.add_argument("--port", type=int, default=8080)
    commands.add_parser("add-project").add_argument("name")
    enroll = commands.add_parser("enroll", help="create a machine and write its token to a new private file")
    enroll.add_argument("machine")
    enroll.add_argument("--project", action="append", required=True)
    enroll.add_argument("--seed", action="store_true", help="may also upload a project's baseline")
    enroll.add_argument("--token-file", type=Path, required=True)
    commands.add_parser("revoke").add_argument("machine")
    args = parser.parse_args()
    args.data.mkdir(mode=0o700, parents=True, exist_ok=True)
    if os.name == "posix" and args.data.stat().st_mode & 0o077:
        parser.error("the data directory must be private to its owner")
    os.umask(0o077)
    try:
        store = Store(args.data / "board.sqlite")
        if args.command == "serve":
            with Server(("127.0.0.1", args.port), store) as server:
                print(f"ready {server.server_address[1]}", flush=True)
                server.serve_forever()
        elif args.command == "add-project":
            store.add_project(args.name)
        elif args.command == "enroll":
            # Claim the file first: a token that cannot be saved must not be created.
            with args.token_file.open("x") as output:
                try:
                    output.write(store.enroll(args.machine, args.project, args.seed) + "\n")
                except BaseException:
                    args.token_file.unlink()
                    raise
        else:
            store.revoke(args.machine)
    except KeyboardInterrupt:
        pass
    except (Invalid, OSError, sqlite3.Error) as error:
        print(f"board: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
