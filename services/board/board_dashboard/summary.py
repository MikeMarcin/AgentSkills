"""Turn the board service's operation log into the numbers on the page. No I/O."""
from datetime import datetime

HOUR = 3600 * 1000
HOLD = 15 * 60 * 1000
OPEN = ("wrong-grant", "wrong-refusal", "unseen", "conflict", "unreported")
NOT_COUNTED = ("void", "waiting")
STATUSES = ("Inbox", "Backlog", "Ready", "In Progress", "Parked", "Blocked", "Done")


class Record:
    """One project, followed entry by entry."""

    def __init__(self, project):
        self.project, self.epoch, self.seq, self.chain = project, None, 0, None
        self.operations, self.findings, self.cards = {}, {}, {}

    def add(self, entry, chain):
        body, effect, seq, kind = entry["body"], entry["effect"], entry["seq"], entry["kind"]
        if kind == "ask" or kind == "report" and "ask" in body:
            ask = body["ask"]
            self.operations[seq] = dict(seq=seq, at=entry["at"], machine=entry["machine"], action=ask["action"], to=ask.get("to"),
                                        card=ask.get("id") or ask.get("area"), count=1, result=None, detail=None, settled=None)
        if kind == "report":
            # After a rebuild the log no longer lists the oldest operations, so any of these may be missing.
            ids = body["report"].get("ids")
            self.change(self.operations, body["operation"], result=body["result"], detail=body["detail"],
                        **(dict(card=ids[0], count=len(ids)) if ids else {}))
            for blocked in effect.get("withdrawn", []):
                self.change(self.operations, blocked, result="wrong-refusal", detail="blocker-withdrawn")
            if "explains" in effect:
                self.change(self.findings, tuple(effect["explains"][:2]), settled="late")
        elif kind == "reconcile":
            for n, found in enumerate(body["findings"]):
                self.findings[seq, n] = dict(seq=seq, n=n, at=entry["at"], machine=None, action="found", to=found["status"],
                                             card=found["card"], count=1, result=found["result"], detail=found["detail"], settled=None)
        elif kind == "settle":
            table, key = (self.findings, (body["seq"], body["n"])) if "n" in body else (self.operations, body["seq"])
            self.change(table, key, settled=body["result"])
        for item in effect.get("items", []):
            before = self.cards.get(item["id"], {})
            owner = item["owner"]["machine"] if item["owner"] else None
            same = before.get("status") == item["status"] and before.get("owner") == owner
            self.cards[item["id"]] = dict(status=item["status"], owner=owner, since=before["since"] if same else entry["at"],
                                          seeded=before.get("seeded", False) if same else kind in ("seed", "base"))
        self.seq, self.chain = seq, chain

    @staticmethod
    def change(table, key, **values):
        if key in table:
            table[key].update(values)


def shown(row, project, names, start, now):
    """One line on the page. `counted` is what the gate calls a real operation."""
    result = row["settled"] or row["result"] or ("waiting" if now - row["at"] < HOLD else "unreported")
    return dict(project=project, number=str(row["seq"]) + (f".{row['n']}" if "n" in row else ""), at=row["at"], card=row["card"],
                action=row["action"], to=row["to"], count=row["count"], detail=row["detail"], result=result,
                machine=label(names, row["machine"]), inside=row["at"] >= start,
                counted=row["at"] >= start and row["action"] != "found" and result not in NOT_COUNTED,
                open=row["settled"] is None and result in OPEN)


def label(names, alias):
    return names.get(alias, alias and "unknown " + alias[:6])


def check(name, value, target, met, progress=None):
    return dict(name=name, value=value, target=target, state="met" if met else "waiting", progress=progress)


def none_allowed(name, rows, result):
    """A mistake is final once a person has confirmed it. Until then it needs a look."""
    found = [r for r in rows if r["result"] == result]
    state = "failed" if any(not r["open"] for r in found) else "review" if found else "met"
    return dict(name=name, value=len(found), target=0, state=state, progress=None)


def summary(settings, records, extra, now):
    """`extra` holds, per project, what only the service knows: how long work has waited to reach Git."""
    gate, names = settings["window"], settings["machines"]
    start = int(datetime.fromisoformat(gate["start"].replace("Z", "+00:00")).timestamp() * 1000)
    everything, per_project, working = [], [], []
    machines = {name: dict(machine=name, operations=0, last=None) for name in names.values()}
    for record in records:
        rows = [shown(r, record.project, names, start, now) for r in (*record.operations.values(), *record.findings.values())]
        everything += rows
        lanes = {s: 0 for s in STATUSES}
        for card, facts in record.cards.items():
            lanes[facts["status"]] += 1
            if facts["status"] == "In Progress":
                working.append(dict(project=record.project, card=card, since=None if facts["seeded"] else facts["since"],
                                    machine=label(names, facts["owner"])))
        per_project.append(dict(project=record.project, operations=sum(r["counted"] for r in rows), lanes=lanes,
                                unsaved=extra[record.project], last=max((r["at"] for r in rows), default=None),
                                open=sum(r["open"] for r in rows)))
    everything.sort(key=lambda r: (-r["at"], r["number"]))
    inside, counted = [r for r in everything if r["inside"]], [r for r in everything if r["counted"]]
    for row in everything:
        if row["machine"]:
            known = machines.setdefault(row["machine"], dict(machine=row["machine"], operations=0, last=None))
            known["last"] = max(known["last"] or 0, row["at"])
            known["operations"] += row["counted"]
    total, late = len(counted), sum(r["result"] == "late" for r in counted)
    active = sum(m["operations"] > 0 for m in machines.values())
    # Rounded down, so 98.96 never reads as 99.
    answered = int(1000 * (total - late) / total) / 10 if total else None
    days = max(0, now - start) / (24 * HOUR)
    checks = [
        check("Operations", total, gate["operations"], total >= gate["operations"], progress=min(1, total / gate["operations"])),
        check("Days", int(days * 10) / 10, gate["days"], days >= gate["days"], progress=min(1, days / gate["days"])),
        check("Machines", active, gate["machines"], active >= gate["machines"], progress=min(1, active / gate["machines"])),
        check("Answered in time", answered, gate["answered_percent"], total and 100 * (total - late) >= gate["answered_percent"] * total),
        none_allowed("Wrong grants", inside, "wrong-grant"),
        none_allowed("Wrong refusals", inside, "wrong-refusal"),
        none_allowed("Unseen changes", inside, "unseen"),
    ]
    states = {c["state"] for c in checks}
    state = next((s for s in ("failed", "review", "waiting") if s in states), "met")
    return dict(now=now, start=start, state=state, checks=checks, other=settings.get("other", []), projects=per_project,
                earliest_end=start + int(gate["days"] * 24 * HOUR), conflicts=sum(r["result"] == "conflict" for r in inside),
                chart=chart(counted, [r.project for r in records], start, max(now, start + int(gate["days"] * 24 * HOUR))),
                machines=sorted(machines.values(), key=lambda m: (-m["operations"], m["machine"])),
                working=sorted(working, key=lambda w: -(w["since"] or 0)),
                attention=[r for r in everything if r["open"]][:100], recent=everything[:30])


def chart(rows, projects, start, end):
    """Operations in equal steps from the start of the window, at most 40 of them."""
    step = next(h * HOUR for h in (3, 6, 12, 24, 48, 168, 24 * 365) if (end - start) / (h * HOUR) <= 40)
    steps = [dict(at=at, counts={p: 0 for p in projects}) for at in range(start, end, step)]
    for row in rows:
        steps[min(len(steps) - 1, (row["at"] - start) // step)]["counts"][row["project"]] += 1
    return dict(step=step, projects=projects, steps=steps)
