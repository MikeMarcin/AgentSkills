"""SQLite storage. Every change is one log entry, applied in one serialized transaction.

An entry carries its own effect, and each is chained to the one before by a hash. The
live database and a rebuilt one are both made by apply(), so they cannot drift apart.
Entries leave this service and may be published, so they never hold real names.
"""
from contextlib import closing, contextmanager
import hashlib
import hmac
import json
from pathlib import Path
import secrets
import sqlite3
import time
import uuid

from . import rules

GENESIS = "0" * 64
UNSAVED_SECONDS = 15 * 60
PAGE_ENTRIES, PAGE_BYTES = 200, 512 * 1024

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta(name TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS machines(
  name TEXT PRIMARY KEY, token_sha256 TEXT NOT NULL UNIQUE, revoked INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS grants(
  machine TEXT NOT NULL REFERENCES machines(name), project TEXT NOT NULL REFERENCES projects(name),
  seed INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(machine, project));
CREATE TABLE IF NOT EXISTS projects(
  name TEXT PRIMARY KEY, epoch TEXT NOT NULL, seq INTEGER NOT NULL DEFAULT 0, chain TEXT NOT NULL,
  saved INTEGER NOT NULL DEFAULT 0, restored INTEGER NOT NULL DEFAULT 0,
  recovering INTEGER NOT NULL DEFAULT 0, baseline TEXT, deferring TEXT NOT NULL DEFAULT '[]');
CREATE TABLE IF NOT EXISTS counters(
  project TEXT NOT NULL, area TEXT NOT NULL, next INTEGER NOT NULL, floor INTEGER NOT NULL,
  PRIMARY KEY(project, area));
CREATE TABLE IF NOT EXISTS items(
  project TEXT NOT NULL, id TEXT NOT NULL, status TEXT NOT NULL, delivered INTEGER NOT NULL,
  version INTEGER NOT NULL, generation INTEGER NOT NULL, token TEXT, git_commit TEXT,
  machine TEXT, worktree TEXT, session TEXT, seq INTEGER, PRIMARY KEY(project, id));
CREATE TABLE IF NOT EXISTS reservations(
  project TEXT NOT NULL, id TEXT NOT NULL, seq INTEGER NOT NULL, PRIMARY KEY(project, id, seq));
CREATE TABLE IF NOT EXISTS operations(
  project TEXT NOT NULL, seq INTEGER NOT NULL, machine TEXT NOT NULL, key TEXT NOT NULL,
  card TEXT, ask_sha256 TEXT NOT NULL, ask TEXT NOT NULL, answer TEXT, asked INTEGER NOT NULL,
  report_sha256 TEXT, report TEXT, reported_seq INTEGER, outcome TEXT, result TEXT, detail TEXT,
  PRIMARY KEY(project, seq), UNIQUE(project, key));
CREATE INDEX IF NOT EXISTS waiting ON operations(project, asked) WHERE outcome IS NULL;
CREATE INDEX IF NOT EXISTS by_card ON operations(project, card) WHERE card IS NOT NULL;
CREATE TABLE IF NOT EXISTS log(
  project TEXT NOT NULL, seq INTEGER NOT NULL, chain TEXT NOT NULL, entry TEXT NOT NULL,
  PRIMARY KEY(project, seq));
CREATE TABLE IF NOT EXISTS recovered(
  project TEXT NOT NULL, seq INTEGER NOT NULL, chain TEXT NOT NULL, entry TEXT NOT NULL,
  PRIMARY KEY(project, seq, chain));
"""


class Conflict(ValueError):
    """A key or baseline was reused for different content."""


class Denied(ValueError):
    """Unknown project or missing permission. Callers cannot tell which."""


class Recovering(ValueError):
    """The project is being rebuilt. Nothing is accepted until that is finished."""


class Gaps(ValueError):
    def __init__(self, missing):
        self.missing = missing
        super().__init__(f"{len(missing)} operations are missing, first {missing[0]}, last {missing[-1]}")


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def link(chain, entry):
    return digest(chain + encode(entry))


def ask_digest(ask):
    """Names and epoch are left out: published entries replace them, retries keep them."""
    return digest(encode({k: v for k, v in ask.items() if k not in ("session", "worktree", "epoch")}))


def report_digest(report):
    return digest(encode({k: v for k, v in report.items() if k != "ask"}))


class View:
    """What the rules may look up while deciding."""

    def __init__(self, db, project, rivals):
        self.db, self.project, self.epoch = db, project["name"], project["epoch"]
        self.deferring = json.loads(project["deferring"])
        self.offered = {i for r in rivals for i in r["answer"].get("ids", [])}

    def next_number(self, area):
        row = self.db.execute("SELECT next FROM counters WHERE project=? AND area=?", (self.project, area)).fetchone()
        offered = [n + 1 for a, n in map(rules.split, self.offered) if a == area]
        return max([row["next"] if row else 1, *offered])

    def done(self, card):
        row = self.db.execute("SELECT delivered FROM items WHERE project=? AND id=?", (self.project, card)).fetchone()
        return bool(row and row["delivered"])

    def known_id(self, card):
        area, number = rules.split(card)
        return number < self.next_number(area)


class Store:
    def __init__(self, path, clock=time.time):
        self.path, self.clock = Path(path), clock
        with self.connect() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.executescript(SCHEMA)
            db.execute("INSERT OR IGNORE INTO meta VALUES('alias-secret', ?)", (secrets.token_hex(32),))
            self.secret = bytes.fromhex(db.execute("SELECT value FROM meta WHERE name='alias-secret'").fetchone()[0])

    @contextmanager
    def connect(self):
        with closing(sqlite3.connect(self.path, timeout=5, isolation_level=None)) as db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA synchronous=FULL")
            db.execute("PRAGMA foreign_keys=ON")
            yield db

    @contextmanager
    def write(self):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                yield db
            except BaseException:
                db.execute("ROLLBACK")
                raise
            db.execute("COMMIT")

    @contextmanager
    def read(self):
        with self.connect() as db:
            db.execute("BEGIN")
            yield db

    def alias(self, kind, value):
        """A keyed hash, so a published name cannot be confirmed by guessing it."""
        return hmac.new(self.secret, f"{kind}:{value}".encode(), hashlib.sha256).hexdigest()[:16]

    def masked(self, names):
        return {kind: self.alias(kind, value) for kind, value in names.items()}

    # Operator actions, run on the service host.

    def add_project(self, name):
        rules.text(name, rules.NAME, "project")
        with self.write() as db:
            self._new_project(db, name)

    @staticmethod
    def _new_project(db, name, recovering=0):
        db.execute("INSERT INTO projects(name, epoch, chain, recovering) VALUES(?,?,?,?)",
                   (name, uuid.uuid4().hex, GENESIS, recovering))

    def enroll(self, machine, projects, seed=False):
        """Return a new token once. Only its hash is stored."""
        rules.text(machine, rules.NAME, "machine")
        token = secrets.token_urlsafe(32)
        with self.write() as db:
            db.execute("INSERT INTO machines(name, token_sha256) VALUES(?,?)", (machine, digest(token)))
            for project in projects:
                db.execute("INSERT INTO grants VALUES(?,?,?)", (machine, project, int(seed)))
        return token

    def revoke(self, machine):
        with self.write() as db:
            if not db.execute("UPDATE machines SET revoked=1 WHERE name=?", (machine,)).rowcount:
                raise rules.Invalid("unknown machine")

    def aliases(self):
        """Who is who in the published log. Only the service host can answer this."""
        with self.connect() as db:
            return {self.alias("machine", r["name"]): r["name"] for r in db.execute("SELECT name FROM machines ORDER BY name")}

    def backup(self, target):
        """Copy the live database, then prove the copy reads back whole."""
        target = Path(target)
        with target.open("xb"):
            pass
        with self.connect() as db, closing(sqlite3.connect(target)) as copy:
            db.backup(copy)
            if copy.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                raise sqlite3.DatabaseError("backup failed its integrity check")

    # The log.

    @staticmethod
    def _head(db, project):
        return db.execute("SELECT * FROM projects WHERE name=?", (project,)).fetchone()

    def _append(self, db, project, kind, body, effect, names, seq=None):
        """Add one entry and apply it. `names` are the real names behind its aliases."""
        head = self._head(db, project)
        entry = dict(seq=head["seq"] + 1, at=int(self.clock() * 1000), kind=kind,
                     machine=self.alias("machine", names["machine"]) if names else None, body=body, effect=effect)
        self._store(db, project, entry, link(head["chain"], entry), names)
        return entry

    def _store(self, db, project, entry, chain, names=None):
        db.execute("INSERT INTO log VALUES(?,?,?,?)", (project, entry["seq"], chain, encode(entry)))
        db.execute("UPDATE projects SET seq=?, chain=? WHERE name=?", (entry["seq"], chain, project))
        self._apply(db, project, entry, names)

    def _apply(self, db, project, entry, names):
        body, effect, seq = entry["body"], entry["effect"], entry["seq"]
        machine = names["machine"] if names else entry["machine"]
        if entry["kind"] in ("seed", "base"):
            db.execute("UPDATE projects SET epoch=?, baseline=?, deferring=? WHERE name=?",
                       (body["epoch"], body["baseline"], encode(body["deferring"]), project))
        elif entry["kind"] == "ask":
            ask = body["ask"]
            db.execute("INSERT INTO operations(project,seq,machine,key,card,ask_sha256,ask,answer,asked) VALUES(?,?,?,?,?,?,?,?,?)",
                       (project, seq, machine, ask["key"], ask.get("id"), ask_digest(ask),
                        encode(dict(ask, **self._places(names))), encode(body["answer"]), entry["at"]))
        elif entry["kind"] == "report":
            report = body["report"]
            if "ask" in body:
                ask = body["ask"]
                db.execute("INSERT INTO operations(project,seq,machine,key,card,ask_sha256,ask,asked) VALUES(?,?,?,?,?,?,?,?)",
                           (project, seq, machine, ask["key"], ask.get("id"), ask_digest(ask),
                            encode(dict(ask, **self._places(names))), entry["at"]))
            db.execute("UPDATE operations SET report_sha256=?, report=?, reported_seq=?, outcome=?, result=?, detail=?"
                       " WHERE project=? AND seq=?",
                       (report_digest(report), encode(report), seq, report["outcome"], body["result"], body["detail"],
                        project, body["operation"]))
            for card in report.get("ids", []):
                db.execute("INSERT INTO reservations VALUES(?,?,?)", (project, card, body["operation"]))
            for blocked in effect.get("withdrawn", []):
                db.execute("UPDATE operations SET result='wrong-refusal', detail='blocker-withdrawn' WHERE project=? AND seq=?",
                           (project, blocked))
        elif entry["kind"] == "restore":
            db.execute("UPDATE projects SET epoch=?, restored=? WHERE name=?", (body["epoch"], seq, project))
        floor = entry["kind"] in ("seed", "base", "restore")
        for area, number in effect.get("next", {}).items():
            db.execute("INSERT INTO counters VALUES(?,?,?,?) ON CONFLICT(project, area) DO UPDATE SET"
                       " next=max(next, excluded.next), floor=max(floor, excluded.floor)",
                       (project, area, number, number if floor else 1))
        for item in effect.get("items", []):
            owner = item["owner"] and (names or dict(item["owner"], machine=item["owner"]["machine"]))
            db.execute("INSERT OR REPLACE INTO items VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", (
                project, item["id"], item["status"], int(item["delivered"]), item["version"], item["generation"],
                item["token"], item["commit"], *((owner[k] for k in ("machine", "worktree", "session")) if owner else (None,) * 3),
                item["seq"]))

    @staticmethod
    def _places(names):
        return {k: names[k] for k in ("worktree", "session")} if names else {}

    def _entries(self, db, project, numbers):
        rows = [db.execute("SELECT chain, entry FROM log WHERE project=? AND seq=?", (project, n)).fetchone()
                for n in numbers if n]
        return [dict(entry=json.loads(r["entry"]), chain=r["chain"]) for r in rows if r]

    # Requests.

    def authenticate(self, token):
        with self.connect() as db:
            row = db.execute("SELECT name FROM machines WHERE token_sha256=? AND revoked=0", (digest(token),)).fetchone()
        return row and row["name"]

    @staticmethod
    def _project(db, machine, project, seed=False, ready=False):
        # Checked inside the caller's transaction, so a revoked token cannot finish a write.
        row = db.execute(
            "SELECT p.*, g.seed FROM projects p JOIN grants g ON g.project=p.name JOIN machines m ON m.name=g.machine"
            " WHERE p.name=? AND m.name=? AND m.revoked=0", (project, machine)).fetchone()
        if row is None or (seed and not row["seed"]):
            raise Denied("not found")
        if (ready or seed) and row["recovering"]:
            raise Recovering("project is being rebuilt")
        if ready and row["baseline"] is None:
            raise Conflict("project has no baseline")
        return row

    def _unsaved(self, db, project):
        """How long the oldest operation has waited to reach Git, in seconds."""
        row = db.execute("SELECT entry FROM log WHERE project=? AND seq>(SELECT saved FROM projects WHERE name=?)"
                         " ORDER BY seq LIMIT 1", (project, project)).fetchone()
        waited = int(self.clock() - json.loads(row["entry"])["at"] / 1000) if row else 0
        return dict(seconds=max(0, waited), warning=waited > UNSAVED_SECONDS)

    def seed(self, machine, project, body):
        rules.fields(body, ("commit", "next", "deferring", "items"))
        rules.text(body["commit"], rules.COMMIT, "commit")
        if not isinstance(body["next"], dict) or not isinstance(body["items"], list) or len(body["items"]) > 20000:
            raise rules.Invalid("invalid baseline")
        counters = {rules.text(a, rules.AREA, "area"): rules.number(n, 1, rules.MAX_NUMBER, "next")
                    for a, n in body["next"].items()}
        if not isinstance(body["deferring"], list):
            raise rules.Invalid("invalid deferring")
        deferring = [rules.one_of(s, rules.STATUSES, "deferring") for s in body["deferring"]]
        items = {}
        for item in body["items"]:
            rules.fields(item, ("id", "status"), ("rejected", "token"))
            card = rules.text(item["id"], rules.CARD, "id")
            area, number = rules.split(card)
            if card in items or counters.get(area, 0) <= number:
                raise rules.Invalid("card repeats or exceeds its counter")
            status = rules.one_of(item["status"], rules.STATUSES, "status")
            if type(item.get("rejected", False)) is not bool:
                raise rules.Invalid("invalid rejected")
            token = rules.text(item["token"], rules.TOKEN, "token") if "token" in item else None
            items[card] = dict(id=card, status=status, delivered=status == "Done" and not item.get("rejected", False),
                               version=1, generation=0, token=token, commit=None, owner=None, seq=1)
        fingerprint = digest(encode(body))
        with self.write() as db:
            row = self._project(db, machine, project, seed=True)
            if row["baseline"] is None:
                self._append(db, project, "seed", dict(
                    commit=body["commit"], epoch=row["epoch"], baseline=fingerprint, deferring=deferring),
                    dict(next=counters, items=list(items.values())), dict(machine=machine))
            elif row["baseline"] != fingerprint:
                raise Conflict("project already has a different baseline")
            return dict(schema="board.v1", project=project, epoch=row["epoch"], cards=len(items),
                        entries=self._entries(db, project, [1]))

    @staticmethod
    def _operation(db, project, machine, key):
        row = db.execute("SELECT * FROM operations WHERE project=? AND key=?", (project, key)).fetchone()
        # A rebuilt operation knows its machine only by an old alias. Its random key identifies it.
        rebuilt = row and row["seq"] <= db.execute("SELECT restored FROM projects WHERE name=?", (project,)).fetchone()[0]
        if row and row["machine"] != machine and not rebuilt:
            raise Conflict("operation key reused")
        return row

    @staticmethod
    def _rivals(db, project, machine, ask, now):
        """Unreported grants held by any other session. They stop counting after the hold."""
        rows = db.execute("SELECT * FROM operations WHERE project=? AND outcome IS NULL AND asked>? AND seq>? ORDER BY seq",
                          (project["name"], (now - rules.HOLD_SECONDS) * 1000, project["restored"])).fetchall()
        rivals = []
        for row in rows:
            other, answer = json.loads(row["ask"]), json.loads(row["answer"])
            same = (row["machine"], other["worktree"], other["session"]) == (machine, ask["worktree"], ask["session"])
            if answer["decision"] == "granted" and not same:
                rivals.append(dict(seq=row["seq"], ask=other, answer=answer))
        return rivals

    @staticmethod
    def _item(db, project, card):
        return db.execute("SELECT * FROM items WHERE project=? AND id=?", (project, card)).fetchone()

    def _current(self, db, project, card):
        row = card and self._item(db, project, card)
        if not row:
            return None
        owner = {k: row[k] for k in ("machine", "worktree", "session")} if row["machine"] else None
        return dict(id=card, status=row["status"], version=row["version"], generation=row["generation"],
                    owner=owner, seq=row["seq"])

    def _response(self, db, project, key, replayed):
        row = db.execute("SELECT * FROM operations WHERE project=? AND key=?", (project, key)).fetchone()
        head = self._head(db, project)
        return dict(
            schema="board.v1", project=project, key=key, seq=row["seq"], epoch=head["epoch"],
            answer=json.loads(row["answer"]) if row["answer"] else None,
            result=row["result"], detail=row["detail"], replayed=replayed, unsaved=self._unsaved(db, project),
            # A replayed receipt is history. Ownership is always read fresh.
            current=self._current(db, project, row["card"]),
            # The client keeps these until Git holds them, so a lost service can be rebuilt.
            entries=self._entries(db, project, dict.fromkeys((row["seq"], row["reported_seq"]))))

    def ask(self, machine, project, ask):
        rules.check_ask(ask)
        names = dict(machine=machine, worktree=ask["worktree"], session=ask["session"])
        with self.write() as db:
            head = self._project(db, machine, project, ready=True)
            prior = self._operation(db, project, machine, ask["key"])
            if prior:
                if prior["ask_sha256"] != ask_digest(ask):
                    raise Conflict("operation key reused")
                return self._response(db, project, ask["key"], True)
            rivals = self._rivals(db, head, machine, ask, self.clock())
            card = self._item(db, project, ask["id"]) if "id" in ask else None
            answer = rules.decide(ask, machine, card, rivals, View(db, head, rivals))
            self._append(db, project, "ask", dict(ask=self._masked_ask(ask, names), answer=answer), {}, names)
            return self._response(db, project, ask["key"], False)

    def _masked_ask(self, ask, names):
        return dict(ask, **{k: v for k, v in self.masked(names).items() if k != "machine"})

    def report(self, machine, project, report):
        """Record what Git did, compare, then follow Git.

        A report may embed its ask, for a client whose ask never arrived."""
        if not isinstance(report, dict):
            raise rules.Invalid("expected an object")
        key, embedded = rules.text(report.get("key"), rules.KEY, "key"), report.get("ask")
        if embedded is not None and rules.check_ask(embedded)["key"] != key:
            raise Conflict("operation key reused")
        with self.write() as db:
            self._project(db, machine, project, ready=True)
            row = self._operation(db, project, machine, key)
            if row is None and embedded is None:
                raise rules.Invalid("report without an ask")
            if row and embedded and row["ask_sha256"] != ask_digest(embedded):
                raise Conflict("operation key reused")
            ask = embedded or json.loads(row["ask"])
            rules.check_report(report, ask)
            if row and row["outcome"] is not None:
                if row["report_sha256"] != report_digest(report):
                    raise Conflict("operation key reused")
                return self._response(db, project, key, True)
            names = dict(machine=machine, worktree=ask["worktree"], session=ask["session"])
            # Compare first: the result describes the state both sides acted on.
            result, detail = self._compare(db, project, row, ask, report) if row else ("late", "never-asked")
            operation = row["seq"] if row else self._head(db, project)["seq"] + 1
            body = dict(report={k: v for k, v in report.items() if k != "ask"}, operation=operation,
                        result=result, detail=detail)
            if row is None:
                body["ask"] = self._masked_ask(ask, names)
            effect = (self._adoption(db, project, names, ask, report, operation, late=row is None)
                      if report["outcome"] == "committed" else dict(withdrawn=self._blocked_by(db, project, operation)))
            self._append(db, project, "report", body, effect, names)
            return self._response(db, project, key, False)

    def _compare(self, db, project, row, ask, report):
        answer, asked = json.loads(row["answer"]), row["seq"]
        if answer["decision"] != "granted":
            blocker = db.execute("SELECT outcome FROM operations WHERE project=? AND seq=?",
                                 (project, answer["blocker"])).fetchone()
            withdrawn = bool(blocker and blocker["outcome"] in ("refused", "failed"))
            return rules.compare(ask, answer, report, withdrawn=withdrawn)
        if ask["action"] != "reserve":
            # Only a second grant is the service's mistake. Work it refused is Git's.
            rival = db.execute(
                "SELECT answer FROM operations WHERE project=? AND card=? AND outcome='committed' AND reported_seq>?",
                (project, ask["id"], asked)).fetchall()
            granted = [r for r in rival if r["answer"] and json.loads(r["answer"])["decision"] == "granted"]
            return rules.compare(ask, answer, report, rival=bool(granted))
        if report["outcome"] != "committed":
            return rules.compare(ask, answer, report)
        area = ask["area"]
        counter = db.execute("SELECT floor FROM counters WHERE project=? AND area=?", (project, area)).fetchone()
        floor = counter["floor"] if counter else 1
        reserved = {r["id"]: r["first"] for r in db.execute(
            "SELECT id, min(seq) AS first FROM reservations WHERE project=? GROUP BY id", (project,))}

        def used(card, before):
            return rules.split(card)[1] < floor or reserved.get(card, before) < before

        start, offered = rules.split(report["ids"][0])[1], rules.split(answer["ids"][0])[1]
        gap = {f"{area}-{n:04}" for n in range(start, offered)}
        if gap:
            gap -= reserved.keys()
            for r in db.execute("SELECT answer FROM operations WHERE project=? AND card IS NULL AND seq<? AND answer IS NOT NULL",
                                (project, asked)):
                gap -= set(json.loads(r["answer"]).get("ids", []))
        return rules.compare(
            ask, answer, report, explained=not gap,
            taken=[i for i in report["ids"] if used(i, float("inf"))],
            offered_taken=any(used(i, asked) for i in answer["ids"]))

    @staticmethod
    def _blocked_by(db, project, operation):
        """Refusals caused by a grant that came to nothing were made for no reason."""
        rows = db.execute("SELECT seq, answer FROM operations WHERE project=? AND seq>? AND result='conflict'",
                          (project, operation)).fetchall()
        return [r["seq"] for r in rows if json.loads(r["answer"]).get("blocker") == operation]

    def _adoption(self, db, project, names, ask, report, operation, late):
        """The effect of following Git."""
        if ask["action"] == "reserve":
            return dict(next={ask["area"]: 1 + max(rules.split(i)[1] for i in report["ids"])})
        status, row = rules.target(ask), self._item(db, project, ask["id"])
        if row and late and row["status"] != ask.get("from"):
            return {}  # Something newer is already known. The reconciler settles it from Git.
        claiming = status == "In Progress"
        if row and claiming and row["status"] == "In Progress" and row["machine"]:
            return {}  # Git holds two claims. Keep the first owner until Git itself is reconciled.
        return dict(items=[dict(
            id=ask["id"], status=status, delivered=status == "Done" and not ask.get("rejected", False),
            version=(row["version"] if row else 0) + 1, generation=(row["generation"] if row else 0) + int(claiming),
            token=ask.get("token"), commit=report["commit"], owner=self.masked(names) if claiming else None,
            seq=operation)])

    def items(self, machine, project, wanted):
        rules.cards(wanted, "id", 64)
        with self.read() as db:
            row = self._project(db, machine, project)
            return dict(schema="board.v1", project=project, epoch=row["epoch"], seq=row["seq"],
                        items={i: self._current(db, project, i) for i in wanted})

    def operation(self, machine, project, key):
        rules.text(key, rules.KEY, "key")
        with self.read() as db:
            self._project(db, machine, project)
            if self._operation(db, project, machine, key) is None:
                raise Denied("not found")
            return self._response(db, project, key, True)

    def totals(self, machine, project):
        with self.read() as db:
            self._project(db, machine, project)
            rows = db.execute("SELECT coalesce(result, CASE WHEN asked>? THEN 'waiting' ELSE 'unreported' END) AS name,"
                              " count(*) AS n FROM operations WHERE project=? GROUP BY name",
                              ((self.clock() - rules.HOLD_SECONDS) * 1000, project))
            return dict(schema="board.v1", project=project, unsaved=self._unsaved(db, project),
                        totals={r["name"]: r["n"] for r in rows})

    # Saving to Git and rebuilding from it.

    def log(self, machine, project, after):
        """Entries after a number, with the chain at that number so a reader can compare."""
        with self.read() as db:
            head = self._project(db, machine, project)
            at = db.execute("SELECT chain FROM log WHERE project=? AND seq=?", (project, after)).fetchone()
            entries, size = [], 0
            for row in db.execute("SELECT chain, entry FROM log WHERE project=? AND seq>? ORDER BY seq LIMIT ?",
                                  (project, after, PAGE_ENTRIES)):
                size += len(row["entry"])
                if entries and size > PAGE_BYTES:
                    break
                entries.append(dict(entry=json.loads(row["entry"]), chain=row["chain"]))
            return dict(schema="board.v1", project=project, epoch=head["epoch"], seq=head["seq"],
                        chain_after=at["chain"] if at else GENESIS if after == 0 else None, entries=entries)

    def saved(self, machine, project, body):
        """Note how much of the log a client just read from Git. Used only for the waiting-time
        warning, so it follows the branch down as well as up."""
        rules.fields(body, ("seq", "chain"))
        rules.number(body["seq"], 0, 2**53, "seq")
        with self.write() as db:
            self._project(db, machine, project)
            row = db.execute("SELECT chain FROM log WHERE project=? AND seq=?", (project, body["seq"])).fetchone()
            if body["seq"] and (row is None or row["chain"] != body["chain"]):
                raise Conflict("Git and the service disagree")
            db.execute("UPDATE projects SET saved=? WHERE name=?", (body["seq"], project))
            return dict(schema="board.v1", project=project, unsaved=self._unsaved(db, project))

    def restore(self, dump):
        """Start a project from a dump made by board_git.py. Finish with finish_restore()."""
        rules.fields(dump, ("schema", "project", "entries", "floors"))
        if dump["schema"] != "board-dump.v1" or not dump["entries"]:
            raise rules.Invalid("not a board dump")
        project = rules.text(dump["project"], rules.NAME, "project")
        with self.write() as db:
            self._new_project(db, project, recovering=1)
            for area, number in dump["floors"].items():
                db.execute("INSERT INTO counters VALUES(?,?,?,?)", (project, rules.text(area, rules.AREA, "area"),
                                                                 *[rules.number(number, 1, rules.MAX_NUMBER + 1, "floor")] * 2))
            for position, item in enumerate(dump["entries"]):
                entry, chain, head = item["entry"], item["chain"], self._head(db, project)
                if position == 0 and entry["kind"] == "base":
                    pass  # A checkpoint has no earlier log to chain from. Git vouches for it.
                elif entry["seq"] != head["seq"] + 1 or link(head["chain"], entry) != chain:
                    raise rules.Invalid(f"the dump is damaged at operation {entry['seq']}")
                self._store(db, project, entry, chain)
            return self._head(db, project)["seq"]

    def recover(self, machine, project, body):
        """Accept entries a client kept, for operations that never reached Git."""
        rules.fields(body, ("entries",))
        if not isinstance(body["entries"], list):
            raise rules.Invalid("invalid entries")
        with self.write() as db:
            head = self._project(db, machine, project)
            if not head["recovering"]:
                raise Conflict("project is not being rebuilt")
            contradicted = 0
            for item in body["entries"]:
                rules.fields(item, ("entry", "chain"))
                entry = rules.fields(item["entry"], ("seq", "at", "kind", "machine", "body", "effect"))
                seq = rules.number(entry["seq"], 1, 2**53, "seq")
                rules.one_of(entry["kind"], ("seed", "ask", "report"), "kind")
                rules.text(item["chain"], rules.re.compile("[a-f0-9]{64}"), "chain")
                known = db.execute("SELECT chain FROM log WHERE project=? AND seq=?", (project, seq)).fetchone()
                if known:
                    contradicted += known["chain"] != item["chain"]
                elif seq > head["seq"]:
                    db.execute("INSERT OR IGNORE INTO recovered VALUES(?,?,?,?)", (project, seq, item["chain"], encode(entry)))
            waiting = db.execute("SELECT count(*) FROM recovered WHERE project=?", (project,)).fetchone()[0]
            return dict(schema="board.v1", project=project, held=waiting, contradicted=contradicted)

    def finish_restore(self, project, accept_gaps=False):
        """Join the recovered entries, end every old claim and open for work."""
        with self.write() as db:
            head = self._head(db, project)
            if head is None or not head["recovering"]:
                raise Conflict("project is not being rebuilt")
            found = {}
            for row in db.execute("SELECT * FROM recovered WHERE project=?", (project,)):
                found.setdefault(row["seq"], []).append(row)
            last = max(found, default=head["seq"])
            chain, missing, joined = head["chain"], [], []
            for seq in range(head["seq"] + 1, last + 1):
                rows = found.get(seq, [])
                # After a gap the link cannot be checked. One candidate is accepted, two are not.
                match = [r for r in rows if missing or link(chain, json.loads(r["entry"])) == r["chain"]]
                if len(match) != 1:
                    missing.append(seq)
                    continue
                joined.append(json.loads(match[0]["entry"]))
                chain = match[0]["chain"]
            if missing and not accept_gaps:
                raise Gaps(missing)
            entries = {e["seq"]: e for e in joined}
            for seq in range(head["seq"] + 1, last + 1):
                entry = entries.get(seq) or dict(seq=seq, at=int(self.clock() * 1000), kind="gap", machine=None, body={}, effect={})
                self._store(db, project, entry, link(self._head(db, project)["chain"], entry))
            owned = db.execute("SELECT * FROM items WHERE project=? AND machine IS NOT NULL ORDER BY id", (project,)).fetchall()
            floors = {r["area"]: r["next"] for r in db.execute("SELECT area, next FROM counters WHERE project=?", (project,))}
            # Someone was told these numbers and may still commit them.
            for row in db.execute("SELECT answer FROM operations WHERE project=? AND card IS NULL AND outcome IS NULL", (project,)):
                for area, number in map(rules.split, json.loads(row["answer"]).get("ids", [])):
                    floors[area] = max(floors.get(area, 1), number + 1)
            self._append(db, project, "restore", dict(epoch=uuid.uuid4().hex, gaps=missing), dict(next=floors, items=[dict(
                id=r["id"], status=r["status"], delivered=bool(r["delivered"]), version=r["version"] + 1,
                generation=r["generation"] + 1, token=r["token"], commit=r["git_commit"], owner=None, seq=r["seq"])
                for r in owned]), None)
            # Only this opens the project. A replayed log may hold the end of an earlier rebuild.
            db.execute("UPDATE projects SET recovering=0 WHERE name=?", (project,))
            db.execute("DELETE FROM recovered WHERE project=?", (project,))
            return dict(seq=self._head(db, project)["seq"], recovered=len(joined), gaps=missing, claims_ended=len(owned))
