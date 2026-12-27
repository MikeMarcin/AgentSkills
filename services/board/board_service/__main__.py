"""Run the service or administer it: python -m board_service --data DIRECTORY COMMAND."""
import argparse
import json
import os
from pathlib import Path
import sqlite3
import sys

from . import backups
from .rules import Invalid
from .server import Server
from .store import Conflict, Gaps, Store


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True, help="private directory for the database")
    commands = parser.add_subparsers(dest="command", required=True)
    serve = commands.add_parser("serve", help="listen on loopback until stopped")
    serve.add_argument("--port", type=int, default=8080)
    serve.add_argument("--backups", type=Path, help="also keep one backup a day in this directory")
    serve.add_argument("--keep", type=int, default=14, help="how many daily backups to keep")
    commands.add_parser("register", help="add projects, machines and access from JSON on standard input, and list them all")
    commands.add_parser("add-project").add_argument("name")
    enroll = commands.add_parser("enroll", help="create a machine and write its token to a new private file")
    enroll.add_argument("machine")
    enroll.add_argument("--project", action="append", required=True)
    enroll.add_argument("--seed", action="store_true", help="may also upload a project's baseline")
    enroll.add_argument("--token-file", type=Path, required=True)
    commands.add_parser("revoke").add_argument("machine")
    commands.add_parser("aliases", help="show which machine each published alias stands for")
    commands.add_parser("backup", help="copy the live database to a new file").add_argument("target", type=Path)
    commands.add_parser("restore-backup", help="with the service stopped, go back to a backup and wait for the machines' receipts"
                        ).add_argument("source", type=Path)
    commands.add_parser("restore", help="start rebuilding a project from a board_git.py dump").add_argument("dump", type=Path)
    finish = commands.add_parser("finish-restore", help="end old claims and open the rebuilt project")
    finish.add_argument("project")
    finish.add_argument("--accept-gaps", action="store_true", help="continue without the listed operations")
    args = parser.parse_args()
    args.data.mkdir(mode=0o700, parents=True, exist_ok=True)
    if os.name == "posix" and args.data.stat().st_mode & 0o077:
        parser.error("the data directory must be private to its owner")
    os.umask(0o077)
    database = args.data / "board.sqlite"
    try:
        if args.command == "restore-backup":
            print(json.dumps(backups.put_back(args.source, database)))
            return 0
        store = Store(database)
        if args.command == "serve":
            with Server(("127.0.0.1", args.port), store) as server:
                if args.backups:
                    backups.start(store, args.backups, args.keep)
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
        elif args.command == "register":
            print(json.dumps(store.register(json.load(sys.stdin))))
        elif args.command == "revoke":
            store.revoke(args.machine)
        elif args.command == "aliases":
            print(json.dumps(store.aliases()))
        elif args.command == "backup":
            store.backup(args.target)
        elif args.command == "restore":
            print(json.dumps(dict(restored=store.restore(json.loads(args.dump.read_text(encoding="utf-8"))))))
        else:
            print(json.dumps(store.finish_restore(args.project, args.accept_gaps)))
    except KeyboardInterrupt:
        pass
    except Gaps as error:
        print(json.dumps(dict(error=str(error), missing=error.missing)))
        return 3
    except (Invalid, Conflict, OSError, ValueError, KeyError, sqlite3.Error) as error:
        print(f"board: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
