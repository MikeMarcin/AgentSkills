"""Read-only inventory. A positive branch check never establishes write access."""

import argparse
import json
from pathlib import Path
import subprocess

import allocation
import project_config


def claim_policy(scope, observation):
    """Conservatively project an adapter's trusted observations for one operation."""
    if (
        not observation
        or observation.get("scope") != scope
        or not observation.get("reachable")
    ):
        return dict(
            guarantee="unknown",
            exclusive=False,
            reason="unavailable or unverified scope",
        )
    if observation.get("writable") is not True:
        return dict(
            guarantee="read-only"
            if observation.get("writable") is False
            else "unknown",
            exclusive=False,
            reason="write access unconfirmed",
        )
    if (
        observation.get("conditional")
        and observation.get("race_winners") == 1
        and observation.get("stale_refused") is True
    ):
        return dict(
            guarantee="conditional",
            exclusive=True,
            reason="qualified for this scope only",
        )
    return dict(
        guarantee="advisory", exclusive=False, reason="global exclusion unproven"
    )


def capabilities(ctx):
    root = ctx.workflow_root
    branch = allocation.git(root, "branch", "--show-current").stdout.strip()
    main = branch == ctx.config["workstreams"]["main"]["branch"]
    if ctx.mode == "personal":
        import personal_lanes

        personal_lanes.validate_pair(ctx)
    operations = {}
    for op in (
        "select",
        "inspect",
        "queue",
        "search",
        "link",
        "dependency-check",
        "import",
        "allocate",
        "file",
        "claim",
        "transition",
        "review-evidence",
        "finish",
        "recover",
        "retry-filing",
        "offline",
        "conditional-reassignment",
        "exclusive-claim",
        "export",
        "retry-transition",
    ):
        if op in (
            "conditional-reassignment",
            "exclusive-claim",
            "export",
            "retry-transition",
        ):
            operations[op] = dict(support="unsupported", allowed=False)
        elif op in (
            "select",
            "inspect",
            "queue",
            "search",
            "dependency-check",
            "offline",
        ):
            operations[op] = dict(support="local-read", allowed="check-on-read")
        else:
            allowed = (
                False
                if not main and op in ("allocate", "file", "import")
                else "unknown"
            )
            operations[op] = dict(support="guarded-workflow", allowed=allowed)
    scope = dict(
        provider="git",
        version=ctx.config["schema"],
        project=ctx.config["project"],
        mode=ctx.mode,
        operation="claim",
    )
    return dict(
        claim_policy=claim_policy(
            scope, dict(scope=scope, reachable=True, writable=None)
        ),
        schema="implement-rfc.tracker.v1",
        project=ctx.config["project"],
        mode=ctx.mode,
        source=str(ctx.source_root),
        workflow=str(root),
        runtime=str(ctx.runtime_root),
        provider="git",
        version=ctx.config["schema"],
        branch=branch,
        operations=operations,
        coordination="checkout-local",
        identity="native board ID within selected Git repository",
        recovery="Inspect receipts, refs and current card before retry. No fallback writer.",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--workflow-root", type=Path)
    parser.add_argument("--mode", choices=["project", "personal"])
    parser.add_argument(
        "--require", help="Check operation support. Does not authorize a write."
    )
    args = parser.parse_args()
    try:
        ctx = project_config.resolve_context(
            repo_root=args.repo_root, mode=args.mode, workflow_root=args.workflow_root
        )
        result = capabilities(ctx)
        print(json.dumps(result))
        if args.require and not result["operations"].get(args.require, {}).get(
            "allowed"
        ):
            raise SystemExit(2)
    except (ValueError, OSError, subprocess.SubprocessError) as e:
        parser.exit(1, json.dumps({"error": str(e), "coordination": "unknown"}) + "\n")


if __name__ == "__main__":
    main()
