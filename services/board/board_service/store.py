"""SQLite storage. Every decision and report is one serialized transaction."""
from contextlib import closing, contextmanager
import hashlib
import json
from pathlib import Path
import secrets
import sqlite3
import time
import uuid

from . import rules

SCHEMA = """
CREATE TABLE IF NOT EXISTS machines(
  name TEXT PRIMARY KEY, token_sha256 TEXT NOT NULL UNIQUE, revoked INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS grants(
  machine TEXT NOT NULL REFERENCES machines(name), project TEXT NOT NULL REFERENCES projects(name),
  seed INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(machine, project));
CREATE TABLE IF NOT EXISTS projects(
  name TEXT PRIMARY KEY, epoch TEXT NOT NULL, seq INTEGER NOT NULL DEFAULT 0,
  baseline TEXT, deferring TEXT NOT NULL DEFAULT '[]');
CREATE TABLE IF NOT EXISTS counters(
  project TEXT NOT NULL, area TEXT NOT NULL, next INTEGER NOT NULL, floor INTEGER NOT NULL,
  PRIMARY KEY(project, area));
CREATE TABLE IF NOT EXISTS items(
  project TEXT NOT NULL, id TEXT NOT NULL, status TEXT NOT NULL, delivered INTEGER NOT NULL,
  version INTEGER NOT NULL, generation INTEGER NOT NULL, machine TEXT, worktree TEXT, session TEXT,
  seq INTEGER, PRIMARY KEY(project, id));
CREATE TABLE IF NOT EXISTS reservations(
  project TEXT NOT NULL, id TEXT NOT NULL, seq INTEGER NOT NULL, PRIMARY KEY(project, id, seq));
CREATE TABLE IF NOT EXISTS operations(
  project TEXT NOT NULL, seq INTEGER NOT NULL, machine TEXT NOT NULL, key TEXT NOT NULL,
  card TEXT, ask_sha256 TEXT NOT NULL, ask TEXT NOT NULL, answer TEXT, asked REAL NOT NULL,
  report_sha256 TEXT, report TEXT, reported REAL, reported_seq INTEGER, outcome TEXT, result TEXT, detail TEXT,
  PRIMARY KEY(project, seq), UNIQUE(project, machine, key));
CREATE INDEX IF NOT EXISTS waiting ON operations(project, asked) WHERE reported IS NULL;
CREATE INDEX IF NOT EXISTS by_card ON operations(project, card) WHERE card IS NOT NULL;
CREATE TABLE IF NOT EXISTS log(
  project TEXT NOT NULL, seq INTEGER NOT NULL, at REAL NOT NULL, kind TEXT NOT NULL,
  machine TEXT NOT NULL, body TEXT NOT NULL, PRIMARY KEY(project, seq));
"""


class Conflict(ValueError):
    """A key or baseline was reused for different content."""


class Denied(ValueError):
    """Unknown project or missing permission. Callers cannot tell which."""


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(value.encode() if isinstance(value, str) else value).hexdigest()


class View:
    """What the rules may look up while deciding."""

    def __init__(self, db, project, deferring, rivals):
        self.db, self.project, self.deferring = db, project, deferring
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

    # Operator actions, run on the service host.

    def add_project(self, name):
        rules.text(name, rules.NAME, "project")
        with self.write() as db:
            db.execute("INSERT INTO projects(name, epoch) VALUES(?,?)", (name, uuid.uuid4().hex))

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

    # Requests.

    def authenticate(self, token):
        with self.connect() as db:
            row = db.execute("SELECT name FROM machines WHERE token_sha256=? AND revoked=0", (digest(token),)).fetchone()
        return row and row["name"]

    @staticmethod
    def _project(db, machine, project, seed=False):
        # Checked inside the caller's transaction, so a revoked token cannot finish a write.
        row = db.execute(
            "SELECT p.*, g.seed FROM projects p JOIN grants g ON g.project=p.name JOIN machines m ON m.name=g.machine"
            " WHERE p.name=? AND m.name=? AND m.revoked=0", (project, machine)).fetchone()
        if row is None or (seed and not row["seed"]):
            raise Denied("not found")
        return row

    def _append(self, db, project, kind, machine, body, now):
        db.execute("UPDATE projects SET seq=seq+1 WHERE name=?", (project,))
        seq = db.execute("SELECT seq FROM projects WHERE name=?", (project,)).fetchone()["seq"]
        db.execute("INSERT INTO log VALUES(?,?,?,?,?,?)", (project, seq, now, kind, machine, encode(body)))
        return seq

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
            rules.fields(item, ("id", "status"), ("rejected",))
            card = rules.text(item["id"], rules.CARD, "id")
            area, number = rules.split(card)
            if card in items or counters.get(area, 0) <= number:
                raise rules.Invalid("card repeats or exceeds its counter")
            status = rules.one_of(item["status"], rules.STATUSES, "status")
            if type(item.get("rejected", False)) is not bool:
                raise rules.Invalid("invalid rejected")
            items[card] = (status, int(status == "Done" and not item.get("rejected", False)))
        fingerprint = digest(encode(body))
        with self.write() as db:
            row = self._project(db, machine, project, seed=True)
            if row["baseline"] is None:
                seq = self._append(db, project, "seed", machine, body, self.clock())
                db.execute("UPDATE projects SET baseline=?, deferring=? WHERE name=?", (fingerprint, encode(deferring), project))
                db.executemany("INSERT INTO counters VALUES(?,?,?,?)", [(project, a, n, n) for a, n in counters.items()])
                db.executemany("INSERT INTO items VALUES(?,?,?,?,1,0,NULL,NULL,NULL,?)",
                               [(project, card, status, delivered, seq) for card, (status, delivered) in items.items()])
            elif row["baseline"] != fingerprint:
                raise Conflict("project already has a different baseline")
            return dict(schema="board.v1", project=project, epoch=row["epoch"], cards=len(items))

    @staticmethod
    def _operation(db, project, machine, key):
        return db.execute("SELECT * FROM operations WHERE project=? AND machine=? AND key=?",
                          (project, machine, key)).fetchone()

    def _rivals(self, db, project, machine, ask, now):
        """Unreported grants held by any other session. They stop counting after the hold."""
        rows = db.execute("SELECT * FROM operations WHERE project=? AND reported IS NULL AND asked>? ORDER BY seq",
                          (project, now - rules.HOLD_SECONDS)).fetchall()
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

    def _response(self, db, project, row, replayed):
        operation = self._operation(db, project, row["machine"], row["key"])
        ask = json.loads(operation["ask"])
        return dict(
            schema="board.v1", project=project, key=operation["key"], seq=operation["seq"],
            epoch=db.execute("SELECT epoch FROM projects WHERE name=?", (project,)).fetchone()["epoch"],
            answer=json.loads(operation["answer"]) if operation["answer"] else None,
            result=operation["result"], detail=operation["detail"], replayed=replayed,
            # A replayed receipt is history. Ownership is always read fresh.
            current=self._current(db, project, ask.get("id")))

    def ask(self, machine, project, ask):
        rules.check_ask(ask)
        body = encode(ask)
        with self.write() as db:
            settings = self._project(db, machine, project)
            if settings["baseline"] is None:
                raise Conflict("project has no baseline")
            prior = self._operation(db, project, machine, ask["key"])
            if prior:
                if prior["ask_sha256"] != digest(body):
                    raise Conflict("operation key reused")
                return self._response(db, project, prior, True)
            now = self.clock()
            rivals = self._rivals(db, project, machine, ask, now)
            card = self._item(db, project, ask["id"]) if "id" in ask else None
            answer = rules.decide(ask, machine, card, rivals,
                                  View(db, project, json.loads(settings["deferring"]), rivals))
            seq = self._append(db, project, "ask", machine, dict(ask=ask, answer=answer), now)
            db.execute("INSERT INTO operations(project,seq,machine,key,card,ask_sha256,ask,answer,asked) VALUES(?,?,?,?,?,?,?,?,?)",
                       (project, seq, machine, ask["key"], ask.get("id"), digest(body), body, encode(answer), now))
            return self._response(db, project, self._operation(db, project, machine, ask["key"]), False)

    def report(self, machine, project, report):
        """Record what Git did, compare, then follow Git.

        A report may embed its ask, for a client whose ask never arrived."""
        if not isinstance(report, dict):
            raise rules.Invalid("expected an object")
        key, embedded = rules.text(report.get("key"), rules.KEY, "key"), report.get("ask")
        if embedded is not None and rules.check_ask(embedded)["key"] != key:
            raise Conflict("operation key reused")
        with self.write() as db:
            if self._project(db, machine, project)["baseline"] is None:
                raise Conflict("project has no baseline")
            row = self._operation(db, project, machine, key)
            if row is None and embedded is None:
                raise rules.Invalid("report without an ask")
            if row and embedded and row["ask_sha256"] != digest(encode(embedded)):
                raise Conflict("operation key reused")
            ask = json.loads(row["ask"]) if row else embedded
            rules.check_report(report, ask)
            fingerprint = digest(encode({k: v for k, v in report.items() if k != "ask"}))
            if row and row["reported"] is not None:
                if row["report_sha256"] != fingerprint:
                    raise Conflict("operation key reused")
                return self._response(db, project, row, True)
            # Compare first: the result describes the state both sides acted on.
            result, detail = self._compare(db, project, row, ask, report) if row else ("late", "never-asked")
            now = self.clock()
            seq = self._append(db, project, "report", machine, report, now)
            if row is None:
                db.execute("INSERT INTO operations(project,seq,machine,key,card,ask_sha256,ask,asked) VALUES(?,?,?,?,?,?,?,?)",
                           (project, seq, machine, key, ask.get("id"), digest(encode(ask)), encode(ask), now))
            db.execute("UPDATE operations SET report_sha256=?, report=?, reported=?, reported_seq=?, outcome=?, result=?, detail=?"
                       " WHERE project=? AND machine=? AND key=?",
                       (fingerprint, encode(report), now, seq, report["outcome"], result, detail, project, machine, key))
            operation = row["seq"] if row else seq
            if report["outcome"] == "committed":
                self._adopt(db, project, machine, ask, report, operation, late=row is None)
            else:
                self._withdraw(db, project, operation)
            return self._response(db, project, self._operation(db, project, machine, key), False)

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

    def _withdraw(self, db, project, seq):
        """A grant came to nothing. Work refused because of it was refused for no reason."""
        for row in db.execute("SELECT seq, answer FROM operations WHERE project=? AND seq>? AND result='conflict'",
                              (project, seq)).fetchall():
            if json.loads(row["answer"]).get("blocker") == seq:
                db.execute("UPDATE operations SET result='wrong-refusal', detail='blocker-withdrawn' WHERE project=? AND seq=?",
                           (project, row["seq"]))

    def _adopt(self, db, project, machine, ask, report, seq, late):
        if ask["action"] == "reserve":
            for card in report["ids"]:
                db.execute("INSERT INTO reservations VALUES(?,?,?)", (project, card, seq))
                area, number = rules.split(card)
                db.execute("INSERT INTO counters VALUES(?,?,?,1) ON CONFLICT(project, area) DO UPDATE SET next=max(next, excluded.next)",
                           (project, area, number + 1))
            return
        card, status = ask["id"], rules.target(ask)
        row = self._item(db, project, card)
        if row and late and row["status"] != ask.get("from"):
            return  # Something newer is already known. The reconciler settles it from Git.
        claiming = status == "In Progress"
        if row and claiming and row["status"] == "In Progress":
            return  # Git holds two claims. Keep the first owner until Git itself is reconciled.
        owner = (machine, ask["worktree"], ask["session"]) if claiming else (None, None, None)
        delivered = int(status == "Done" and not ask.get("rejected", False))
        if row:
            db.execute("UPDATE items SET status=?, delivered=?, version=version+1, generation=generation+?,"
                       " machine=?, worktree=?, session=?, seq=? WHERE project=? AND id=?",
                       (status, delivered, int(claiming), *owner, seq, project, card))
        else:
            db.execute("INSERT INTO items VALUES(?,?,?,?,1,?,?,?,?,?)",
                       (project, card, status, delivered, int(claiming), *owner, seq))

    def items(self, machine, project, wanted):
        rules.cards(wanted, "id", 64)
        with self.connect() as db:
            db.execute("BEGIN")
            row = self._project(db, machine, project)
            return dict(schema="board.v1", project=project, epoch=row["epoch"], seq=row["seq"],
                        items={i: self._current(db, project, i) for i in wanted})

    def operation(self, machine, project, key):
        rules.text(key, rules.KEY, "key")
        with self.connect() as db:
            db.execute("BEGIN")
            self._project(db, machine, project)
            row = self._operation(db, project, machine, key)
            if row is None:
                raise Denied("not found")
            return self._response(db, project, row, True)

    def totals(self, machine, project):
        with self.connect() as db:
            db.execute("BEGIN")
            self._project(db, machine, project)
            rows = db.execute("SELECT coalesce(result, CASE WHEN asked>? THEN 'waiting' ELSE 'unreported' END) AS name,"
                              " count(*) AS n FROM operations WHERE project=? GROUP BY name",
                              (self.clock() - rules.HOLD_SECONDS, project))
            return dict(schema="board.v1", project=project, totals={r["name"]: r["n"] for r in rows})
