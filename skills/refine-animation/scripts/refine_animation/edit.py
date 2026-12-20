"""Deterministic world-space control curves for a small, editable reference rig."""
from copy import deepcopy
from math import dist, isfinite, sqrt

from . import decode, digest, require
from .receipt import local_read, reopen

BIPED = {"root", "body", "shoulder", "tip", "plant", "rear"}
TRIPOD = {"root", "body", "tip", "plant", "rear", "third"}


def sample(keys, frame):
    """Cubic ease between authored samples, with held ends."""
    if frame <= keys[0][0]:
        return keys[0][1:]
    for a, b in zip(keys, keys[1:]):
        if frame <= b[0]:
            t = (frame - a[0]) / (b[0] - a[0])
            t = t * t * (3 - 2 * t)
            return [x + t * (y - x) for x, y in zip(a[1:], b[1:])]
    return keys[-1][1:]


def hinge(start, end, lengths, bend):
    """Two-link IK in a constant-X plane. Select the elbow or knee bend explicitly."""
    a, b = lengths
    d = dist(start, end)
    require(start[0] == end[0] and 0 < d and abs(a - b) <= d <= a + b, "unreachable")
    along = (a*a - b*b + d*d) / (2*d)
    height = bend * sqrt(max(0, a*a - along*along))
    dy, dz = ((end[i] - start[i]) / d for i in (1, 2))
    return [start[0], start[1] + along*dy - height*dz, start[2] + along*dz + height*dy]


def solve(pose, rig):
    if rig["kind"] == "hinge":
        pose["elbow"] = hinge(pose["shoulder"], pose["tip"], rig["arm"], 1)
        for foot in ("plant", "rear"):
            hip = [pose[foot][0], *pose["body"][1:]]
            pose[foot + "_knee"] = hinge(hip, pose[foot], rig["leg"], -1)
    return {k: [round(v, 8) for v in point] for k, point in pose.items()}


def evaluate(rig, curves, count):
    require(type(count) is int and 0 < count <= 100_000, "sample-limit")
    names = rig["names"]
    require(rig["kind"] in ("hinge", "tripod"), "unsupported-rig")
    roles = BIPED if rig["kind"] == "hinge" else TRIPOD
    require(set(names) == roles and len(set(names.values())) == len(roles)
            and set(curves) == set(names.values()), "missing-control")
    for keys in curves.values():
        require(keys and all(len(k) == 4 and type(k[0]) is int and 0 <= k[0] < count
                             and all(type(v) in (float, int) and isfinite(v) for v in k[1:]) for k in keys)
                and all(a[0] < b[0] for a, b in zip(keys, keys[1:])), "invalid-keys")
    return [solve({role: sample(curves[name], i) for role, name in names.items()}, rig)
            for i in range(count)]


def build(profile, receipt, key, resolve, target, plan, approved_plan_digest, read_staged=local_read):
    """Replay a reviewed map or manual beat sheet. No DCC or embedded code is loaded."""
    require(digest(plan) == approved_plan_digest, "unreviewed-plan")
    raw = reopen(profile, receipt, key, resolve, read_staged)
    take = receipt["checkout"]["take"]
    source = decode(raw)
    rig = source["rig"]
    require((rig["id"], source["track"], source["timebase"]) ==
            (take["rig"], take["track"], take["timebase"]), "source-mismatch")
    require(take["first"] == 0 and take["end_exclusive"] == source["count"], "full-track-required")
    count = source["count"]
    require((plan["source_rest"], plan["target_rest"]) == (digest(rig), digest(target)), "stale-map")
    require(plan["source_sha256"] == take["source"]["sha256"], "stale-source")
    imported = evaluate(rig, source["curves"], count)
    if plan["route"] == "retarget":
        require(rig["kind"] == target["kind"] == "hinge", "hand-keys-required")
        mapping = {name: target["names"][role] for role, name in rig["names"].items()}
        require(mapping == plan["map"], "role-mismatch")
        controls = {dst: source["curves"][src] for src, dst in mapping.items()}
    else:
        require(plan["route"] == "hand-key" and plan.get("beats") and plan.get("exceptions"),
                "hand-keys-required")
        controls = plan["beats"]
    editable = deepcopy(controls)
    require(set(plan["edits"]) <= set(editable), "unknown-control")
    editable.update(deepcopy(plan["edits"]))
    export = evaluate(target, editable, count)
    recipe = dict(tool="world-hinge/1", space="metres Y-up Z-forward", interpolation="smoothstep",
                  scale=1, timebase=source["timebase"], take=take, grant_sha256=digest(receipt["checkout"]["grants"]),
                  source_rig=rig, target_rig=target, plan=plan, plan_sha256=approved_plan_digest,
                  operations=["import", plan["route"], "replace-controls", "solve", "sample"],
                  imported_sha256=digest(imported), solve_sha256=digest(controls),
                  editable_sha256=digest(editable), export_sha256=digest(export))
    return dict(recipe=recipe, imported=imported, solve=deepcopy(controls), editable=editable, export=export)
