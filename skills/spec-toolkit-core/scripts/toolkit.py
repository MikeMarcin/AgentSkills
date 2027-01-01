"""Read-only compatibility preview for explicitly selected local records."""

import argparse
import hashlib
import json
from pathlib import Path

import board_model
import project_config

# Reader, public entry point and exact major understood by that producer.
READERS = {
    "issue": ("spec-toolkit-core", "issue_board.py", "implement-rfc.card.v1"),
    "plan": ("spec-toolkit-core", "milestone_plan.py", "implement-rfc.milestone-plan.v1"),
    "coordination": ("spec-toolkit-core", "shared_board.py", "shared-board.v1"),
    "guidance": ("agent-docs", "agent_docs.py", "agent-docs.v1"),
    "curation": ("agent-docs", "curator.py", "agent-docs.curator.v1"),
    "history": ("agent-docs", "history.py", "curator.catalog.v1"),
    "review": ("attended-review", "review_inbox.py", "review.handback.v1"),
    "measurement": ("improve", "results.py", "improvement.result.v1"),
}


def preview(skills, policy, action, project):
    package, script, schema = READERS[action]
    setting = policy["actions"].get(action)
    if setting is None:
        return dict(state="disabled")
    if not (skills / package / "scripts" / script).is_file():
        return dict(state="unavailable", reader=package)
    if not isinstance(setting, dict) or set(setting) != {"input", "versions"}:
        raise ValueError("configure input and versions")
    versions = setting["versions"]
    if not (
        isinstance(versions, list)
        and len(versions) == 2
        and all(type(x) is int and x > 0 for x in versions)
        and versions[0] <= 1 <= versions[1]
    ):
        raise ValueError("unsupported reader range")
    path = Path(setting["input"])
    if not path.is_absolute() or path.is_symlink() or not path.is_file():
        raise ValueError("expected an explicit local file")
    raw = path.read_bytes()
    record = (
        board_model.parse_matter(raw, path).values
        if action == "issue"
        else json.loads(raw)
    )
    if not isinstance(record, dict) or record.get("schema") != schema:
        raise ValueError("incompatible record, expected " + schema)
    owner = record.get("project", project)
    if action == "review":
        owner = record["scope"]["project"]
    elif action == "coordination":
        owner = record["current"]["project"]
    if owner != project:
        raise ValueError("different project")
    return dict(
        state="compatible",
        reader=package,
        entrypoint=script,
        schema=schema,
        sha256=hashlib.sha256(raw).hexdigest(),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", required=True, type=Path)
    parser.add_argument("--skills", required=True, type=Path)
    parser.add_argument("--policy", required=True, type=Path)
    parser.add_argument("--action", choices=READERS)
    args = parser.parse_args()
    try:
        ctx = project_config.resolve_context(repo_root=args.repo_root)
        project = ctx.config["project"]
        policy = json.loads(args.policy.read_bytes())
        if (
            not isinstance(policy, dict)
            or policy.get("schema") != "spec-toolkit.v1"
            or policy.get("project") != project
            or not isinstance(policy.get("actions"), dict)
            or set(policy["actions"]) - READERS.keys()
        ):
            raise ValueError("check policy version, project and actions")
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print(json.dumps(dict(error=str(exc))))
        return 2
    results = {}
    for name in [args.action] if args.action else READERS:
        try:
            results[name] = preview(args.skills, policy, name, project)
        except (ValueError, KeyError, TypeError, OSError) as exc:
            results[name] = dict(state="incompatible", error=str(exc))
    print(json.dumps(dict(project=project, actions=results, evidence_verified=False)))
    if args.action and results[args.action]["state"] != "compatible":
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
