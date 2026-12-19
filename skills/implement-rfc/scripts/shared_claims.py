"""Compare an observed version, pinned Git body and authority inside the write transaction."""

import uuid
from pathlib import Path

import board_model
import shared_evidence as evidence
from shared_intake import locate, require

ACTIONS = {
    "claim",
    "release",
    "attach",
    "pause",
    "submit",
    "finish",
    "reassign",
    "revise",
    "review",
    "landing",
    "restore",
}


def binding(state, cid):
    row = state["items"][cid]
    return {
        "conditions": evidence.conditions(state, cid),
        **{
            k: row.get(k)
            for k in (
                "id",
                "version",
                "owner",
                "claim",
                "generation",
                "locator",
                "status",
            )
        },
    }


def prepare(a, snapshot):
    require(snapshot["schema"] == "shared-board.v1", "expected online snapshot")
    state = snapshot["current"]
    data = dict(expected_epoch=state["epoch"], reason=a.reason)
    if a.action == "restore":
        return data
    expected = binding(state, a.id)
    loc = expected["locator"]
    require(loc, "awaiting publication")
    if a.action == "revise":
        new, body = locate(a.root, a.ref, a.commit, loc["path"])
        fields = board_model.parse_matter(body, Path(loc["path"])).values
        require(fields["id"] == a.id and "status" not in fields, "wrong shared body")
        data.update(
            locator=new,
            depends_on=fields["depends_on"],
            edges=fields.get("metadata", {}).get("edges", []),
            external=fields.get("external_depends_on", []),
        )
    else:
        checked, _ = locate(a.root, loc["ref"], loc["commit"], loc["path"])
        require(checked == loc, "unavailable pinned content")
    if a.action == "review":
        data["proof"] = evidence.review(a.evidence, state["project"], a.candidate)
    if a.action == "landing":
        data["proof"] = evidence.landing(a.root, a.ref, a.commit, a.path, a.evidence)
    return dict(data, id=a.id, expected=expected, to=a.to, evidence=a.evidence)


def relinquish(row):
    row.update(owner=None, claim=None, status="ready", generation=row["generation"] + 1)


def transition(state, actor, role, r, config):
    action = r["action"]
    require(r["expected_epoch"] == state["epoch"], "stale epoch")
    if action in ("restore", "reassign", "revise", "review", "landing"):
        require(
            role == "coordinator" and r.get("reason") and r["reason"].strip(),
            "coordinator reconciliation required",
        )
    if action == "restore":
        state["epoch"] = uuid.uuid4().hex
        for item in state["items"].values():
            if item["owner"]:
                # A restore fences the old worker. It cannot resolve a pending review.
                paused = item["status"] == "paused"
                relinquish(item)
                if paused:
                    item["status"] = "paused"
                item["version"] += 1
        return dict(epoch=state["epoch"], reason=r["reason"])
    cid = r["id"]
    row = state["items"][cid]
    require(
        binding(state, cid) == r["expected"]
        and row["status"] not in ("reserved", "retired", "published")
        and (row["status"] != "done" or action in ("review", "landing")),
        "stale or immutable binding",
    )
    if action in ("review", "landing"):
        require(r["proof"]["kind"] == action, "wrong receipt type")
        if row.get(action) == r["proof"]:
            return dict(binding=binding(state, cid), duplicate=True)
        evidence.ingest(row, r["proof"], config)
    elif action == "revise":
        require(r["locator"]["path"] == row["locator"]["path"], "unstable path")
        row.setdefault("history", []).append(binding(state, cid))
        relinquish(row)
        row.update(
            review=None,
            landing=None,
            edges=r["edges"],
            locator=r["locator"],
            depends_on=r["depends_on"],
            external=r["external"],
        )
    elif action == "release":
        require(row["owner"] == actor, "not owner")
        relinquish(row)
    else:
        conditions = evidence.conditions(state, cid)
        require(conditions is not None, "prerequisites unresolved")
        if action in ("claim", "reassign"):
            if action == "claim":
                require(
                    row["status"] == "ready" and not row["owner"], "already claimed"
                )
                owner = actor
            else:
                owner = r["to"]
                require(
                    row["owner"] and config["sessions"].get(owner) == "worker",
                    "invalid reassignment",
                )
            row.update(
                prerequisites=conditions,
                status="in-progress",
                owner=owner,
                generation=row["generation"] + 1,
                claim=uuid.uuid4().hex,
            )
        else:
            require(
                row["owner"] == actor
                and row["status"] == "in-progress"
                and row["prerequisites"] == conditions,
                "not active owner",
            )
            require(
                r.get("evidence") and r["evidence"].strip(),
                "evidence reference required",
            )
            row.setdefault("evidence", []).append(
                dict(claim=row["claim"], action=action, reference=r["evidence"])
            )
            if action == "finish":
                row.update(
                    status="done",
                    owner=None,
                    claim=None,
                    completed_version=row["version"] + 1,
                )
            elif action == "pause":
                row["status"] = "paused"
    row["version"] += 1
    return dict(binding=binding(state, cid), reason=r.get("reason"))
