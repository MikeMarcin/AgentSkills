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
  recovering INTEGER NOT NULL DEFAULT 0, reconciled TEXT, baseline TEXT, deferring TEXT NOT NULL DEFAULT '[]');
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
  on_main TEXT, settled TEXT, settled_reason TEXT,
  PRIMARY KEY(project, seq), UNIQUE(project, key));
CREATE INDEX IF NOT EXISTS waiting ON operations(project, asked) WHERE outcome IS NULL;
CREATE INDEX IF NOT EXISTS by_card ON operations(project, card) WHERE card IS NOT NULL;
CREATE TABLE IF NOT EXISTS findings(
  project TEXT NOT NULL, seq INTEGER NOT NULL, n INTEGER NOT NULL, card TEXT NOT NULL, status TEXT,
  git_commit TEXT NOT NULL, result TEXT NOT NULL, detail TEXT NOT NULL, settled TEXT, settled_reason TEXT,
  PRIMARY KEY(project, seq, n));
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

    def __init__(self, db, project, offered):
        self.db, self.project, self.epoch = db, project["name"], project["epoch"]
        self.deferring = json.loads(project["deferring"])
        self.offered = offered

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

    def register(self, wanted):
        """Add what is missing and return everything registered. Nothing is ever removed or replaced.

        Each machine makes its own token and sends only the hash, so no token has to travel."""
        rules.fields(wanted, ("projects", "machines"))
        with self.write() as db:
            for project in wanted["projects"]:
                if not self._head(db, rules.text(project, rules.NAME, "project")):
                    self._new_project(db, project)
            for machine in wanted["machines"]:
                rules.fields(machine, ("name", "token_sha256", "projects"), ("seed",))
                name = rules.text(machine["name"], rules.NAME, "machine")
                token = rules.text(machine["token_sha256"], rules.re.compile("[a-f0-9]{64}"), "token_sha256")
                known = db.execute("SELECT * FROM machines WHERE name=?", (name,)).fetchone()
                if known and (known["revoked"] or known["token_sha256"] != token):
                    raise Conflict(f"{name} is revoked or has another token; register the machine under a new name")
                if not known:
                    db.execute("INSERT INTO machines(name, token_sha256) VALUES(?,?)", (name, token))
                for project in machine["projects"]:
                    if not self._head(db, project):
                        raise rules.Invalid(f"unknown project {project}")
                    db.execute("INSERT INTO grants VALUES(?,?,?) ON CONFLICT DO UPDATE SET seed=max(seed, excluded.seed)",
                               (name, project, int(machine.get("seed") is True)))
            return self._registered(db)

    @staticmethod
    def _registered(db):
        machines = {r["name"]: dict(revoked=bool(r["revoked"]), projects=[
            g["project"] for g in db.execute("SELECT project FROM grants WHERE machine=? ORDER BY project", (r["name"],))])
            for r in db.execute("SELECT * FROM machines ORDER BY name").fetchall()}
        return dict(projects=[r["name"] for r in db.execute("SELECT name FROM projects ORDER BY name")], machines=machines)

    def reopen(self):
        """After going back to a backup, accept nothing until the machines have sent what it lacks.

        Without this, a claim made since the backup would be given out a second time."""
        with self.write() as db:
            db.execute("UPDATE projects SET recovering=1 WHERE baseline IS NOT NULL")
            return self._registered(db)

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
            db.execute("UPDATE projects SET epoch=?, baseline=?, deferring=?, reconciled=? WHERE name=?",
                       (body["epoch"], body["baseline"], encode(body["deferring"]), body["commit"], project))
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
            if "explains" in effect:
                found_seq, n, commit = effect["explains"]
                db.execute("UPDATE findings SET settled='late', settled_reason='reported-later' WHERE project=? AND seq=? AND n=?",
                           (project, found_seq, n))
                db.execute("UPDATE operations SET on_main=? WHERE project=? AND seq=?", (commit, project, body["operation"]))
        elif entry["kind"] == "reconcile":
            db.execute("UPDATE projects SET reconciled=? WHERE name=?", (body["commit"], project))
            for operation, commit in body["matched"]:
                db.execute("UPDATE operations SET on_main=? WHERE project=? AND seq=?", (commit, project, operation))
            for n, found in enumerate(body["findings"]):
                db.execute("INSERT INTO findings(project,seq,n,card,status,git_commit,result,detail) VALUES(?,?,?,?,?,?,?,?)",
                           (project, seq, n, found["card"], found["status"], found["commit"], found["result"], found["detail"]))
        elif entry["kind"] == "settle":
            table, extra = ("findings", (body["n"],)) if "n" in body else ("operations", ())
            db.execute(f"UPDATE {table} SET settled=?, settled_reason=? WHERE project=? AND seq=?" + " AND n=?" * len(extra),
                       (body["result"], body["reason"], project, body["seq"], *extra))
        elif entry["kind"] == "restore":
            db.execute("UPDATE projects SET epoch=?, restored=? WHERE name=?", (body["epoch"], seq, project))
        floor = entry["kind"] in ("seed", "base", "restore")
        for area, number in effect.get("next", {}).items():
            db.execute("INSERT INTO counters VALUES(?,?,?,?) ON CONFLICT(project, area) DO UPDATE SET"
                       " next=max(next, excluded.next), floor=max(floor, excluded.floor)",
                       (project, area, number, number if floor else 1))
        for item in effect.get("items", []):
            owner = item["owner"]
            if owner and names:
                # Only a report makes a claim. A reconcile keeps the owner that is already there.
                owner = names if entry["kind"] == "report" else self._item(db, project, item["id"])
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

    @staticmethod
    def _board(counters, cards):
        """Check a whole board as read from Git."""
        found = {}
        for item in cards:
            rules.fields(item, ("id", "status"), ("rejected", "token"))
            card = rules.text(item["id"], rules.CARD, "id")
            area, number = rules.split(card)
            if card in found or counters.get(area, 0) <= number:
                raise rules.Invalid("card repeats or exceeds its counter")
            status = rules.one_of(item["status"], rules.STATUSES, "status")
            if type(item.get("rejected", False)) is not bool:
                raise rules.Invalid("invalid rejected")
            token = rules.text(item["token"], rules.TOKEN, "token") if "token" in item else None
            found[card] = dict(status=status, delivered=status == "Done" and not item.get("rejected", False), token=token)
        return found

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
        items = {card: dict(facts, id=card, version=1, generation=0, commit=None, owner=None, seq=1)
                 for card, facts in self._board(counters, body["items"]).items()}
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
    def _unreported(db, project, machine, ask, now):
        """Grants still waiting for their report. They stop counting after the hold.

        Only another session's grant can compete for a card. Numbers are different: one session
        may reserve twice at once, so its own open offers count too."""
        rows = db.execute("SELECT * FROM operations WHERE project=? AND outcome IS NULL AND asked>? AND seq>? ORDER BY seq",
                          (project["name"], (now - rules.HOLD_SECONDS) * 1000, project["restored"])).fetchall()
        rivals, offered = [], set()
        for row in rows:
            other, answer = json.loads(row["ask"]), json.loads(row["answer"])
            offered |= set(answer.get("ids", []))
            same = (row["machine"], other["worktree"], other["session"]) == (machine, ask["worktree"], ask["session"])
            if answer["decision"] == "granted" and not same:
                rivals.append(dict(seq=row["seq"], ask=other, answer=answer))
        return rivals, offered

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
            entries=self._entries(db, project, dict.fromkeys((*self._own(db, head), row["seq"], row["reported_seq"]))))

    @staticmethod
    def _own(db, head):
        """Entries made on this host by a rebuild. No client sent them, so give them out until Git holds them."""
        if head["restored"] <= head["saved"]:
            return []
        return [r["seq"] for r in db.execute("SELECT seq FROM log WHERE project=? AND seq>? AND seq<=? AND"
                                             " json_extract(entry, '$.kind') IN ('restore', 'gap') ORDER BY seq",
                                             (head["name"], head["saved"], head["restored"]))]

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
            rivals, offered = self._unreported(db, head, machine, ask, self.clock())
            card = self._item(db, project, ask["id"]) if "id" in ask else None
            answer = rules.decide(ask, machine, card, rivals, View(db, head, offered))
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
            if report["outcome"] in rules.DONE:
                explains = self._explains(db, project, ask, report)
                effect = self._adoption(db, project, names, ask, report, operation, late=row is None or bool(explains))
                if explains:
                    effect["explains"] = explains
            else:
                effect = dict(withdrawn=self._blocked_by(db, project, operation))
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
                "SELECT answer FROM operations WHERE project=? AND card=? AND outcome IN ('committed','written') AND reported_seq>?",
                (project, ask["id"], asked)).fetchall()
            granted = [r for r in rival if r["answer"] and json.loads(r["answer"])["decision"] == "granted"]
            return rules.compare(ask, answer, report, rival=bool(granted))
        if report["outcome"] not in rules.DONE:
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

    @staticmethod
    def _explains(db, project, ask, report):
        """A change the reconciler could not account for, now that its report has arrived."""
        card = report["ids"][0] if ask["action"] == "reserve" else ask["id"]
        status = None if ask["action"] == "reserve" else rules.target(ask)
        row = db.execute("SELECT seq, n, git_commit FROM findings WHERE project=? AND card=? AND status IS ? AND result='unseen'"
                         " AND settled IS NULL ORDER BY git_commit=? DESC, seq, n LIMIT 1",
                         (project, card, status, report.get("commit"))).fetchone()
        return row and list(row)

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
            token=ask.get("token"), commit=report.get("commit"), owner=self.masked(names) if claiming else None,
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
            rows = db.execute("SELECT name, count(*) AS n FROM (SELECT coalesce(settled, result, CASE WHEN asked>? THEN"
                              " 'waiting' ELSE 'unreported' END) AS name FROM operations WHERE project=? UNION ALL"
                              " SELECT coalesce(settled, result) FROM findings WHERE project=?) GROUP BY name",
                              ((self.clock() - rules.HOLD_SECONDS) * 1000, project, project))
            use = db.execute("SELECT count(*) AS operations, count(DISTINCT machine) AS machines, min(asked) AS since,"
                             " coalesce(sum(result='late'), 0) AS unanswered FROM operations WHERE project=?", (project,)).fetchone()
            return dict(schema="board.v1", project=project, unsaved=self._unsaved(db, project),
                        totals={r["name"]: r["n"] for r in rows}, **dict(use))

    def open(self, machine, project):
        """Everything a person still has to look at, oldest first."""
        with self.read() as db:
            head = self._project(db, machine, project)
            marks = ",".join("?" * len(rules.OPEN))
            found = [dict(seq=r["seq"], n=r["n"], card=r["card"], to=r["status"], result=r["result"], detail=r["detail"],
                          commit=r["git_commit"])
                     for r in db.execute(f"SELECT * FROM findings WHERE project=? AND settled IS NULL AND result IN ({marks})",
                                         (project, *rules.OPEN))]
            for r in db.execute(f"SELECT * FROM operations WHERE project=? AND settled IS NULL AND (result IN ({marks})"
                                " OR (outcome IS NULL AND asked<=?))",
                                (project, *rules.OPEN, (self.clock() - rules.HOLD_SECONDS) * 1000)):
                ask, report = json.loads(r["ask"]), json.loads(r["report"] or "{}")
                found.append(dict(seq=r["seq"], card=r["card"] or (report.get("ids") or [ask["area"]])[0], action=ask["action"],
                                  machine=r["machine"], at=r["asked"], result=r["result"] or "unreported", detail=r["detail"],
                                  commit=report.get("commit")))
            ahead = [dict(card=i["id"], status=i["status"], seq=i["seq"], machine=o["machine"], at=o["asked"])
                     for i in db.execute("SELECT * FROM items WHERE project=? ORDER BY seq", (project,))
                     if (o := self._ahead(db, project, i))]
            found.sort(key=lambda f: (f["seq"], f.get("n", 0)))
            return dict(schema="board.v1", project=project, reconciled=head["reconciled"], count=len(found), open=found[:200],
                        ahead_count=len(ahead), ahead=ahead[:200])

    # Comparison with the main branch.

    @staticmethod
    def _ahead(db, project, item):
        """The reported work behind this status, if the main branch does not show it yet."""
        return db.execute("SELECT * FROM operations WHERE project=? AND seq=? AND outcome IN ('committed','written')"
                          " AND on_main IS NULL AND settled IS NOT 'void'", (project, item["seq"])).fetchone()

    def reconcile(self, machine, project, body):
        """Account for every board change on main since the last call, then follow main.

        Each change is matched to one reported operation. What is left over was never reported."""
        rules.fields(body, ("previous", "commit", "changes", "next", "items"))
        rules.text(body["commit"], rules.COMMIT, "commit")
        if not isinstance(body["next"], dict) or not all(isinstance(body[k], list) and len(body[k]) <= 20000 for k in ("changes", "items")):
            raise rules.Invalid("invalid board")
        counters = {rules.text(a, rules.AREA, "area"): rules.number(n, 1, rules.MAX_NUMBER, "next") for a, n in body["next"].items()}
        board = self._board(counters, body["items"])
        for change in body["changes"]:
            rules.fields(change, ("commit", "at"), ("id", "from", "to", "ids"))
            rules.text(change["commit"], rules.COMMIT, "commit")
            rules.number(change["at"], 0, 2**53, "at")
            if "ids" in change:
                if not rules.cards(change["ids"], "ids", 64):
                    raise rules.Invalid("invalid ids")
            else:
                rules.text(change.get("id"), rules.CARD, "id")
                for key in ("from", "to"):
                    if change.get(key) is not None:
                        rules.one_of(change[key], rules.STATUSES, key)
        with self.write() as db:
            head = self._project(db, machine, project, ready=True)
            if body["previous"] != head["reconciled"]:
                raise Conflict("another machine reconciled first")
            matched, findings, effect = self._account(db, head, board, counters, body)
            if matched or findings or effect:
                self._append(db, project, "reconcile", dict(commit=body["commit"], matched=matched, findings=findings), effect,
                             dict(machine=machine))
            else:
                db.execute("UPDATE projects SET reconciled=? WHERE name=?", (body["commit"], project))
            seq = self._head(db, project)["seq"]
            return dict(schema="board.v1", project=project, commit=body["commit"], matched=len(matched), findings=findings,
                        entries=self._entries(db, project, [seq]) if matched or findings or effect else [])

    def _account(self, db, head, board, counters, body):
        project, matched, findings, changed = head["name"], [], [], {}
        begin = json.loads(db.execute("SELECT entry FROM log WHERE project=? ORDER BY seq LIMIT 1", (project,)).fetchone()["entry"])
        waiting = {}
        for row in db.execute("SELECT * FROM operations WHERE project=? AND outcome IN ('committed','written') AND on_main IS NULL"
                              " ORDER BY seq", (project,)):
            ask, report = json.loads(row["ask"]), json.loads(row["report"])
            key = tuple(report["ids"]) if ask["action"] == "reserve" else (ask["id"], rules.target(ask))
            waiting.setdefault(key, []).append((row["seq"], report.get("commit")))
        reserved = {r["id"] for r in db.execute("SELECT id FROM reservations WHERE project=?", (project,))}
        known = {r["id"]: r for r in db.execute("SELECT * FROM items WHERE project=?", (project,))}
        landed = {}

        def find(card, status, commit, result, detail):
            findings.append(dict(card=card, status=status, commit=commit, result=result, detail=detail))
            changed[card] = commit

        for change in body["changes"]:
            commit, card, to = change["commit"], change.get("id"), change.get("to")
            candidates = waiting.get(tuple(change["ids"]) if "ids" in change else (card, to), [])
            if candidates:
                # Prefer the very commit that was reported. A rebase changes it, so fall back to the oldest.
                pick = next((c for c in candidates if c[1] == commit), candidates[0])
                candidates.remove(pick)
                matched.append([pick[0], commit])
                landed[pick[0]] = commit
            elif change["at"] < begin["at"] // 1000:
                find(card or change["ids"][0], to, commit, "imported", "before-enrollment")
            elif "ids" in change:
                find(change["ids"][0], None, commit, "unseen", "reservation")
            elif to is None:
                find(card, None, commit, "unseen", "card-removed")
            elif change.get("from") is None and card not in known and card in reserved and to in ("Inbox", "Backlog", "Ready"):
                # Packs are written by hand. The service checked these numbers when they were reserved.
                find(card, to, commit, "imported", "new-card")
            else:
                find(card, to, commit, "unseen", "new-card" if change.get("from") is None else "status")
        items, base = [], begin["seq"] if begin["kind"] == "base" else 0
        for card, facts in board.items():
            item = known.get(card)
            same = item is not None and all(facts[k] == (bool(item[k]) if k == "delivered" else item[k]) for k in ("status", "delivered"))
            if item is not None:
                operation = self._ahead(db, project, item)
                commit = landed.get(item["seq"])
                if same and commit and item["git_commit"] != commit:
                    # Cite the commit main has. The reported one may be gone after a rebase.
                    items.append(self._row(item, commit=commit))
                    continue
                if same or (operation and item["seq"] not in landed):
                    continue
                if not operation and item["seq"] <= base and card not in changed:
                    continue  # Reported before the rebuild. Its operation is no longer listed.
            if card not in changed:
                find(card, facts["status"], body["commit"], "unseen", "state")
            claiming = facts["status"] == "In Progress"
            items.append(dict(facts, id=card, version=(item["version"] if item else 0) + 1,
                              generation=(item["generation"] if item else 0) + int(claiming),
                              commit=changed[card], owner=None, seq=head["seq"] + 1))
        higher = {a: n for a, n in counters.items()
                  if n > max((r["next"] for r in db.execute("SELECT next FROM counters WHERE project=? AND area=?", (project, a))), default=1)}
        for area, number in higher.items():
            if not any(f["card"].startswith(area + "-") and (f["status"] is None or f["detail"] == "before-enrollment")
                       for f in findings):
                find(f"{area}-{number - 1:04}", None, body["commit"], "unseen", "counter")
        effect = {k: v for k, v in (("items", items), ("next", higher)) if v}
        return matched, findings, effect

    def _row(self, row, **change):
        owner = {k: row[k] for k in ("machine", "worktree", "session")} if row["machine"] else None
        return dict(dict(id=row["id"], status=row["status"], delivered=bool(row["delivered"]), version=row["version"],
                         generation=row["generation"], token=row["token"], commit=row["git_commit"],
                         owner=owner and self.masked(owner), seq=row["seq"]), **change)

    def settle(self, machine, project, body):
        """A person's final word on one operation or finding. The first result stays in the log."""
        rules.fields(body, ("seq", "result", "reason"), ("n",))
        rules.number(body["seq"], 1, 2**53, "seq")
        rules.one_of(body["result"], rules.FINAL, "result")
        rules.text(body["reason"], rules.REASON, "reason")
        if "n" in body:
            rules.number(body["n"], 0, 20000, "n")
        with self.write() as db:
            self._project(db, machine, project, ready=True)
            table, extra = ("findings", (body["n"],)) if "n" in body else ("operations", ())
            if not db.execute(f"SELECT 1 FROM {table} WHERE project=? AND seq=?" + " AND n=?" * len(extra),
                              (project, body["seq"], *extra)).fetchone():
                raise Denied("not found")
            entry = self._append(db, project, "settle", body, {}, dict(machine=machine))
            return dict(schema="board.v1", project=project, entries=self._entries(db, project, [entry["seq"]]))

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
                rules.one_of(entry["kind"], ("seed", "ask", "report", "reconcile", "settle", "restore", "gap"), "kind")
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
