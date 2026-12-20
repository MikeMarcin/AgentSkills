"""Exercise both linked skills offline and optionally keep new synthetic comparison bundles."""
import argparse
from contextlib import chdir
from copy import deepcopy
from hashlib import sha256
import json
from math import dist
from pathlib import Path
from random import Random
import subprocess
import sys
from tempfile import TemporaryDirectory

from animation_strips import strips

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ("acquire-animation", "refine-animation")


def prepare(root, packages, adapter):
    links = root / ".agents/skills"
    links.mkdir(parents=True)
    (root / "work").mkdir()
    for skill in SKILLS:
        link = links / skill
        link.symlink_to(packages / skill, target_is_directory=True)
        sys.path.insert(0, str(link / "scripts"))
        config = root / ".mask/skill-config" / skill
        config.mkdir(parents=True)
        schema = (link / "references/schema.json").read_bytes()
        data = dict(project=root.name, principal=root.name + "-artist", audience="internal",
                    revision="v1", scratch="work", adapter=adapter, contract="animation-exchange/1.0",
                    schema_sha256=sha256(schema).hexdigest())
        (config / "project.json").write_text(json.dumps(data))
    sys.path.insert(0, str(links / "refine-animation/tests"))


def measure(poses):
    from rigs import MARKER, PAD

    drift = max(dist((p["plant"][0], p["plant"][2]), (PAD[0], PAD[2])) for p in poses[6:17])
    height = max(abs(p["plant"][1] - PAD[1]) for p in poses[6:17])
    distances = [dist(p["tip"], MARKER) for p in poses]
    contact = next((i for i, d in enumerate(distances) if d <= .005), None)
    root = dist(poses[0]["root"][::2], poses[-1]["root"][::2])
    settled = all(p == poses[22] for p in poses[23:])
    checks = dict(plant=drift <= .002, pad=height <= .002, contact=contact == 12,
                  settled=settled, root=root == 0)
    return dict(drift_mm=round(drift*1000, 4), height_mm=round(height*1000, 4),
                first_contact=contact, at_12_mm=round(distances[12]*1000, 4),
                settled_by_22=settled, root_mm=root*1000,
                faults=[name for name, ok in checks.items() if not ok])


def variants(edit, target):
    from refine_animation.edit import evaluate

    outputs, metrics = {}, {}
    for name, faults in (("control", ["plant", "contact"]), ("candidate", []),
                         ("slide", ["plant"]), ("late", ["contact"])):
        keys = deepcopy(edit["editable"])
        if "plant" in faults:
            keys[target["names"]["plant"]][-1][3] += .03
        if "contact" in faults:
            keys[target["names"]["tip"]][3][0] += 2
        poses = evaluate(target, keys, 25)
        metrics[name] = measure(poses)
        assert metrics[name]["faults"] == faults, metrics
        assert metrics[name]["first_contact"] == (14 if "contact" in faults else 12)
        assert metrics[name]["drift_mm"] == (30 if "plant" in faults else 0)
        outputs[name] = poses
    assert outputs["candidate"] == edit["export"]
    return outputs, metrics


def expect(reason, action):
    try:
        action()
    except ValueError as error:
        assert str(error) == reason, str(error)
        return reason
    raise AssertionError("missing refusal " + reason)


def acquire(root, raw):
    import acquire_animation as a
    from acquire_animation.exchange import artifact, validate
    from acquire_animation.search import listing, search
    from acquire_animation.stage import stage

    p = a.profile(root)
    query, result, *_ = a.decode((a.PACKAGE / "references/examples.json").read_bytes())
    query.update(project=p.project, audience=p.audience, request_id=p.project + "-reach",
                 uses=["list", "view", "read", "store", "derive"])
    rows = []
    preview = b"synthetic thumbnail"
    for take_id in ("step-01", "other", "wrong", "restricted", "cedar-private"):
        row = deepcopy(result["hits"][0])
        source = raw if take_id == "step-01" else raw + take_id.encode()
        row["take"].update(take_id=take_id, source=artifact("reach", take_id, source))
        row["take"]["landmarks"].insert(2, dict(name="follow", sample=15, confidence="authored"))
        row["preview"] = artifact("preview", "r1", preview)
        if take_id == "wrong":
            row["take"]["support"] = "right"
        rows.append(row)
    Random(42).shuffle(rows)
    catalog = dict(coverage="complete", snapshot="course-v1", as_of="2026-12-20T00:00:00Z", hits=rows)
    file = root / "index.json"
    providers = {"listing": listing(file), "memory": lambda session, q: deepcopy(catalog)}
    reads = []
    change = {}

    def visible(session, take, item, use):
        return take["take_id"] not in ("restricted", "cedar-private")

    def resolve(session, take, use):
        if change.get("release") is False:
            return None
        return dict(use=use, policy_revision=session.project + "-policy", project=session.project,
                    audience=session.audience, evidence_ref="synthetic-only",
                    artifact_sha256=take["source"]["sha256"],
                    decision="deny" if change.get("deny") == use or use not in query["uses"] else "allow",
                    valid_until=change.get("expiry", "2099-01-01T00:00:00Z"))

    def read(session, take):
        reads.append(take["take_id"])
        assert take["take_id"] == "step-01"
        return change.get("raw", raw)

    def lookup():
        file.write_bytes(a.encode(catalog))
        return search(p, query, providers, visible)

    for coverage in ("partial", "unavailable"):
        catalog.update(coverage=coverage, hits=rows if coverage == "partial" else [])
        found, _ = lookup()
        assert found["coverage"] == coverage and found["diagnostics"] == [coverage + "-catalog"]
    catalog.update(coverage="complete", hits=rows)
    found, selection = lookup()
    shortlist = [row["take"]["take_id"] for row in found["hits"]]
    assert shortlist == ["other", "step-01"]

    def checkout():
        return stage(p, query, found, selection, "step-01", "r1", providers=providers,
                     visible=visible, resolve=resolve, read_original=read)

    receipt, key = checkout()
    assert reads == ["step-01"]
    failures = {}
    for case, update, reason in [
        ("rights", {"deny": "derive"}, "denied:derive"),
        ("consent", {"release": False}, "missing-grant:derive"),
        ("expiry", {"expiry": "2001-01-01T00:00:00Z"}, "expired:derive"),
        ("changed", {"raw": raw[:-1] + b"!"}, "artifact-mismatch"),
        ("proxy", {"raw": preview}, "artifact-mismatch"),
    ]:
        change.update(update)
        failures[case] = expect(reason, checkout)
        change.clear()
    catalog["snapshot"] = "new"
    lookup()
    failures["snapshot"] = expect("stale-snapshot", checkout)
    failures["version"] = expect("contract-version", lambda: validate(dict(query, contract="animation-exchange/2.0")))
    assert reads == ["step-01"] * 3
    assert list(p.scratch.iterdir()) == [p.scratch / (key + ".source")]
    assert (p.scratch / (key + ".source")).read_bytes() == raw
    return receipt, key, resolve, dict(shortlist=shortlist, reads=reads, refusals=failures)


def exercise(root, output):
    import refine_animation as f
    from refine_animation.edit import build, evaluate
    from refine_animation.review import comparison, decide
    from rigs import CEDAR, REED, MARKER, PAD, edit_plan, performance

    target = CEDAR if root.name == "cedar" else REED
    raw = performance()
    receipt, key, resolve, report = acquire(root, raw)
    profile = f.profile(root)
    plan = edit_plan(target)
    if target is REED:
        incompatible = dict(edit_plan(CEDAR), target_rest=f.digest(target))
        report["map"] = expect("hand-keys-required", lambda: build(
            profile, receipt, key, resolve, target, incompatible, f.digest(incompatible)))
    report["rest"] = expect("stale-map", lambda: build(
        profile, receipt, key, resolve, dict(target, id="changed"), plan, f.digest(plan)))
    passes = []
    for _ in range(2):
        with TemporaryDirectory(dir=root) as workspace:
            edit = build(profile, receipt, key, resolve, target, plan, f.digest(plan))
            path = Path(workspace) / "action.json"
            path.write_bytes(f.encode(edit))
            action = f.decode(path.read_bytes())
            assert evaluate(target, action["editable"], 25) == action["export"]
            passes.append(f.digest(action))
    assert passes[0] == passes[1]
    outputs, metrics = variants(edit, target)
    report.update(replay_sha256=passes, max_replay_delta_m=0, metrics=metrics, route=plan["route"])
    files = {name: f.encode(poses) for name, poses in outputs.items()}
    files.update({k: f.encode(edit[k]) for k in ("recipe", "solve", "editable", "imported")})
    files.update(strips(outputs["control"], outputs["candidate"], MARKER, PAD))
    files["measurements"] = f.encode(report)
    context = dict(project=profile.project, audience=profile.audience, tier="synthetic",
                   presentation=dict(views=["side", "audience"], size=[960, 720], hz=24,
                                     speeds=[1, .25], pad=PAD, marker=MARKER, renderer="strip-v1"))
    request = receipt["query"]["request_id"]
    pending = comparison(request, context, files)

    def simulated(ref):
        return dict(complete=True, fingerprint=f.digest(pending), decision="prefer-candidate")

    assert decide(pending, context, files, "synthetic", "simulated", simulated)["decision"] == "prefer-candidate"
    for scope, data in [(dict(context, audience="other"), files), (dict(context, tier="runtime"), files),
                        (context, dict(files, recipe=b"changed")), (context, dict(files, candidate=b"changed"))]:
        changed = comparison(request, scope, data)
        expect("stale-verdict", lambda: decide(changed, scope, data, scope["tier"], "simulated", simulated))
    expect("proof-tier", lambda: decide(pending, context, files, "runtime", "simulated", simulated))
    assert pending["decision"] == "pending"

    dest = output / root.name
    dest.mkdir()
    for name, data in files.items():
        (dest / (name if name.endswith(".png") else name + ".json")).write_bytes(data)
    for name, value in (("review", pending), ("context", context), ("receipt", receipt)):
        (dest / (name + ".json")).write_bytes(f.encode(value))
    (dest / "original.json").write_bytes(raw)
    return dict(report, receipt_sha256=key, input_sha256=f.digest(raw),
                export_sha256=f.digest(files["candidate"]), review_sha256=f.digest(pending))


def check_bundle(dest, report):
    import refine_animation as f
    from refine_animation.exchange import check_bytes, validate, bind

    def read(name):
        return f.decode((dest / (name + ".json")).read_bytes())

    for path in dest.glob("*.json"):
        data = path.read_bytes()
        for forbidden in (b"restricted", b"cedar-private", b"file://", b"ssh://", b"Bearer ",
                          b"reed-artist", b"cedar-artist", b"/Users/", b"/home/", b"/tmp/"):
            assert forbidden not in data, path.name
    receipt, review = read("receipt"), read("review")
    assert f.digest(receipt) == report["receipt_sha256"]
    assert f.digest(review) == report["review_sha256"]
    bind(receipt["query"], receipt["results"], receipt["checkout"])
    check_bytes(receipt["checkout"]["staged"], (dest / "original.json").read_bytes())
    validate(review, "review")
    assert f.digest(read("context")) == review["context_sha256"]
    for item in [review[k] for k in ("candidate", "control", "recipe")] + review["evidence"]:
        name = item["id"]
        check_bytes(item, (dest / (name if name.endswith(".png") else name + ".json")).read_bytes())


def run(output, packages):
    with TemporaryDirectory() as tmp, chdir(tmp):
        roots = [Path(tmp).resolve() / name for name in ("cedar", "reed")]
        for root, adapter in zip(roots, ("listing", "memory")):
            prepare(root, packages, adapter)
        import acquire_animation as a
        import refine_animation as f
        for root in (*roots, roots[0]):
            for module in (a, f):
                p = module.profile(root)
                assert p.project == root.name and p.scratch == root / "work"
                assert module.PACKAGE == (packages / module.SKILL).resolve()
                file = root / ".mask/skill-config" / module.SKILL / "project.json"
                saved = file.read_bytes()
                assert p.fingerprint == module.digest(module.decode(saved))
                file.unlink()
                expect("missing-context", lambda: module.profile(root))
                file.write_bytes(saved)
        reports = {root.name: exercise(root, output) for root in roots}
    for name, report in reports.items():
        check_bundle(output / name, report)
    assert reports["cedar"]["shortlist"] == reports["reed"]["shortlist"]
    assert reports["cedar"]["export_sha256"] != reports["reed"]["export_sha256"]
    return dict(contract=a.VERSION, schema_sha256=a.SCHEMA_SHA256, consumers=reports,
                verdict="pending", proof="synthetic", stale_verdict_controls=4)


def block_network(event, args):
    if event.startswith("socket."):
        raise RuntimeError("The synthetic course is offline")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="new directory for synthetic artifacts")
    parser.add_argument("--skills", type=Path, default=ROOT / "skills", help="selected package directory")
    args = parser.parse_args()
    if not __debug__:
        parser.error("exercise requires assertions")
    sys.addaudithook(block_network)
    with TemporaryDirectory() as tmp:
        output = args.output.resolve() if args.output else Path(tmp).resolve() / "course"
        output.mkdir(parents=True)
        report = run(output, args.skills.resolve())
        report["package_sha256"] = {}
        for skill in SKILLS:
            folder = args.skills / skill
            manifest = {p.relative_to(folder).as_posix(): sha256(p.read_bytes()).hexdigest()
                        for p in folder.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
            report["package_sha256"][skill] = sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest()
        # Label only clean source inputs. A disposable install is identified by its caller.
        if args.skills.resolve() == ROOT / "skills" and (ROOT / ".git").exists():
            paths = ["scripts/animation_course.py", "scripts/animation_strips.py",
                     *("skills/" + name for name in SKILLS)]
            status = subprocess.check_output(["git", "status", "--porcelain", "--", *paths], cwd=ROOT)
            if not status:
                report["revision"] = subprocess.check_output(
                    ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        summary = json.dumps(report, indent=2, sort_keys=True)
        (output / "conformance.json").write_text(summary + "\n")
        print(summary)


if __name__ == "__main__":
    main()
