"""One verified copy of the database a day, and the way back to one."""
from contextlib import closing
import datetime
import os
import re
import sqlite3
import sys
import threading
import time

from .store import Store

NAME = re.compile(r"board-\d{4}-\d{2}-\d{2}\.sqlite")


def daily(store, folder, keep, today):
    """Make today's backup if it is missing. Older ones go only after it has succeeded."""
    target = folder / f"board-{today}.sqlite"
    if target.exists():
        return
    partial = folder / "partial.sqlite"
    partial.unlink(missing_ok=True)
    store.backup(partial)
    os.replace(partial, target)
    for old in sorted(p for p in folder.iterdir() if NAME.fullmatch(p.name))[:-keep]:
        old.unlink()


def start(store, folder, keep):
    if keep < 1 or not folder.is_dir():
        raise ValueError("backups need an existing directory and at least one copy")

    def run():
        while True:
            try:
                daily(store, folder, keep, datetime.datetime.now(datetime.timezone.utc).date())
            except (OSError, sqlite3.Error) as error:
                print(f"board: no backup today: {error}", file=sys.stderr, flush=True)
            time.sleep(600)
    threading.Thread(target=run, daemon=True).start()


def put_back(source, database):
    """Make a backup the live database. The database it replaces is kept beside it.

    The copy is closed to ordinary requests before it goes live, so an old one is never served."""
    fresh = database.with_name("restoring.sqlite")
    fresh.unlink(missing_ok=True)
    with closing(sqlite3.connect(f"{source.resolve(strict=True).as_uri()}?immutable=1", uri=True)) as old, closing(sqlite3.connect(fresh)) as copy:
        old.backup(copy)
        if copy.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise sqlite3.DatabaseError("the backup failed its integrity check")
    registered = Store(fresh).reopen()
    kept = f"{database.name}.replaced-{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}"
    for suffix in ("-wal", "-shm", ""):  # SQLite finds the first two by the name of the third.
        part = database.with_name(database.name + suffix)
        if part.exists():
            part.rename(database.with_name(kept + suffix))
    os.replace(fresh, database)
    return registered
