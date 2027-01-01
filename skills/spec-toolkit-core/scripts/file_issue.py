"""Preview or resume one authorized Git filing. Never switches writers."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import uuid

import allocation
import board_model as board
import board_shadow
import issue_board
import project_config
import spec_links


def file_issue(ctx, draft, area, apply):
    root, config = ctx.workflow_root, ctx.config
    if ctx.mode == "personal":
        import personal_lanes

        personal_lanes.validate_pair(ctx)
        personal_lanes.assert_reservation_authority(ctx)
    data = draft.read_bytes()
    matter = board.parse_matter(data, draft)
    fields = matter.values
    if (
        fields.get("id") != "DRAFT-0001"
        or fields.get("status") != "Backlog"
        or fields.get("rfcs") != []
        or fields.get("depends_on") != []
        or set(fields)
        != {"schema", "id", "title", "status", "rfcs", "depends_on", "metadata"}
        or board.schema_errors(fields, draft, config)
        or not isinstance(fields["metadata"], dict)
        or set(fields["metadata"])
        - {"filing_id", "origin", "epic", "initiative", "specs"}
    ):
        raise ValueError("expected one independent author-issue draft")
    specs = spec_links.links(fields["metadata"])
    key = "file-" + uuid.UUID(fields["metadata"]["filing_id"]).hex
    digest = hashlib.sha256(data).hexdigest()
    purpose = json.dumps([config["project"], area, digest])
    issue_board.require_valid(root, config)
    result = allocation.allocate(
        root,
        config,
        area=area,
        count=1,
        reserve_for=key,
        purpose=purpose,
        dry_run=not apply,
        replay=True,
        shadow=ctx.mode == "project",
    )
    (cid,) = result["ids"]
    info = dict(
        id=cid,
        filing=key,
        digest=digest,
        project=config["project"],
        mode=ctx.mode,
        source=str(ctx.source_root),
        workflow=str(root),
        runtime=str(ctx.runtime_root),
    )
    if specs:
        info["spec_problems"] = spec_links.problems(ctx.source_root, specs)
    if "receipt" not in result:
        return dict(
            info,
            state="commit-reservation" if apply else "preview",
            paths=result["changed_paths"] if apply else [],
        )
    receipt = result["receipt"]
    counter = config["next_id"]["path"]
    if config["next_id"]["mode"] == "per-area":
        counter += "/" + cid.split("-")[0]

    def committed(path):
        return (
            allocation.git(
                root, "cat-file", "-e", "HEAD:" + path, check=False
            ).returncode
            == 0
            and not allocation.git(root, "status", "--porcelain", "--", path).stdout
        )

    with issue_board.board_lock(root):
        if not all(map(committed, (receipt, counter))):
            return dict(info, state="commit-reservation", paths=[counter, receipt])
        cards = issue_board.require_valid(root, config)
        for item in cards.values():
            if (
                item.fields.get("metadata", {}).get("filing_id")
                == fields["metadata"]["filing_id"]
            ):
                if (
                    item.id != cid
                    or item.fields["metadata"].get("draft_sha256") != digest
                ):
                    raise ValueError("conflicting live identity")
                return dict(
                    info, state="existing", path=item.path.relative_to(root).as_posix()
                )
        if (
            cid in cards
            or allocation.git(
                root,
                "log",
                "-1",
                "--format=%H",
                "--all",
                "--",
                config["issue_root"] + "/*/" + cid + "-*.md",
            ).stdout
        ):
            raise ValueError("missing or reused filing, reconcile history")
        path = board.safe_path(
            root,
            root
            / config["issue_root"]
            / config["lanes"]["backlog"]
            / (cid + "-issue.md"),
        )
        content = matter.updated(
            {"id": cid, "metadata": dict(fields["metadata"], draft_sha256=digest)}
        )
        with board_shadow.watch(
            root, config, "file", cid, skip=not apply or ctx.mode != "project"
        ) as seen:
            issue_board.require_valid(root, config, {path: content})
            if apply:
                path.parent.mkdir(parents=True, exist_ok=True)
                issue_board.apply_changes({path: content}, {path: None})
                seen.done("written")
        return dict(
            info,
            state="commit-card" if apply else "reserved",
            path=path.relative_to(root).as_posix(),
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--workflow-root", type=Path)
    parser.add_argument("--mode", choices=["project", "personal"])
    parser.add_argument("--area")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("draft", type=Path)
    args = parser.parse_args()
    try:
        ctx = project_config.resolve_context(
            repo_root=args.repo_root, mode=args.mode, workflow_root=args.workflow_root
        )
        print(json.dumps(file_issue(ctx, args.draft, args.area, args.apply)))
    except (
        ValueError,
        OSError,
        KeyError,
        TypeError,
        AttributeError,
        subprocess.SubprocessError,
    ) as e:
        parser.exit(1, json.dumps({"error": str(e)}) + "\n")


if __name__ == "__main__":
    main()
