import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SKILL = Path(__file__).resolve().parents[1]


class RepeatContext(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.scratch = Path(temp.name)
        self.root = self.scratch / "project"
        self.root.mkdir()
        skill = SKILL
        if sys.platform != "win32":
            skill = self.scratch / "agent-docs"
            skill.symlink_to(SKILL, target_is_directory=True)
        self.script = skill / "scripts" / "agent_docs.py"
        self.receipt = self.scratch / "first.json"

    def run_cli(self, args, *, code=0):
        result = subprocess.run(
            [sys.executable, "-IB", self.script, "--root", self.root, *args],
            cwd=self.root,
            capture_output=True,
        )
        self.assertEqual(result.returncode, code, (result.stdout, result.stderr))
        return json.loads(result.stdout), len(result.stdout)

    def context(self, *args, path="lib.py", task="test", code=0):
        return self.run_cli(("context", path, "--task", task, *args), code=code)

    def git(self, *args):
        result = subprocess.run(
            ["git", "-C", self.root, "-c", "user.name=Test", "-c",
             "user.email=test@example.invalid", *args],
            check=True,
            capture_output=True,
            text=True,
        )
        return result.stdout.strip()

    def test_short_sections_across_tasks_paths_and_revisions(self):
        guidance = self.root / "AGENTS.md"
        headings = [f"Check {i}" for i in range(15)]
        guidance.write_text(
            "".join(f"## {heading}\nRead this.\n" for heading in headings)
            + "## Task: design\nReview the proposal.\n"
            + "## Task: test\nVerify the fixture.\n"
        )
        for area in ("lib", "app"):
            (self.root / area).mkdir()
            (self.root / area / "AGENTS.md").write_text("Scope-specific instruction.\n")
        self.git("init", "-b", "main")
        self.git("add", ".")
        self.git("commit", "-m", "original")
        old = self.git("rev-parse", "HEAD")
        first, _ = self.context(
            "--rev", old, "--record-seen", self.receipt, path="lib/code.py", task="design"
        )
        self.assertEqual(len(first["matches"]), 17)
        self.assertNotIn("Scope-specific", self.receipt.read_text())
        self.git("commit", "--allow-empty", "-m", "unrelated revision")
        new = self.git("rev-parse", "HEAD")
        full, full_bytes = self.context("--rev", new, path="app/code.py")
        second = self.scratch / "second.json"
        repeat, repeat_bytes = self.context(
            "--rev", new, "--seen", self.receipt, "--record-seen", second,
            path="app/code.py",
        )
        self.assertLess(repeat_bytes, full_bytes // 2)
        shared, task, local = repeat["matches"]
        self.assertEqual(shared, {
            "path": "AGENTS.md", "revision": new, "sha256": full["matches"][0]["sha256"],
            "scope": ".", "reason": "instructions inherited", "reused": True,
            "lines": list(range(1, 30, 2)),
        })
        self.assertIn("Verify the fixture.", task["text"])
        self.assertEqual(local["path"], "app/AGENTS.md")
        self.assertIn("Scope-specific instruction.", local["text"])
        again, _ = self.context("--rev", new, "--seen", second, path="app/code.py")
        self.assertTrue(all(row["reused"] for row in again["matches"]))
        returned, _ = self.context(
            "--rev", new, "--seen", second, path="lib/code.py", task="design"
        )
        self.assertTrue(all(row["reused"] for row in returned["matches"]))

        registry = self.root / ".agent-docs.json"
        registry.write_text(json.dumps({"schema": "agent-docs.v1", "sources": [], "budget": 64}))
        limited, _ = self.context(path="app/code.py", code=2)
        self.assertIn("AGENTS.md: context budget exceeded", limited["issues"])
        fitted, _ = self.context("--seen", self.receipt, path="app/code.py")
        self.assertEqual(
            [row["text"] for row in fitted["matches"][1:]], [task["text"], local["text"]]
        )
        registry.unlink()

        guidance.write_text(guidance.read_text().replace("Verify the fixture.", "New check."))
        current, _ = self.context("--seen", second, path="app/code.py")
        changed = [row for row in current["matches"] if row["path"] == "AGENTS.md"]
        self.assertTrue(all("text" in row for row in changed))
        self.assertIn("New check.", changed[-1]["text"])

    def test_checks_seen_evidence_and_keeps_reading_after_exhaustion(self):
        self.root.joinpath("AGENTS.md").write_text(
            "## Common\nRule output = json\n[Evidence](proof.md#L2)\n"
            "## Task: test\n" + "An unread test instruction. " * 20 + "\n"
            "## Task: test\nRule output = binary\n"
        )
        proof = self.root / "proof.md"
        proof.write_text("First line\nOriginal proof\n")
        self.root.joinpath("guide.md").write_text("## Contract\nKeep inputs ordered.\n")
        registry = self.root / ".agent-docs.json"
        contract = {
            "path": "guide.md", "kind": "contract", "status": "current",
            "anchors": [{"path": "proof.md", "text": "Original proof",
                         "sha256": hashlib.sha256(proof.read_bytes()).hexdigest()}],
        }
        cfg = {"schema": "agent-docs.v1", "sources": [contract]}
        registry.write_text(json.dumps(cfg))
        self.context("--record-seen", self.receipt, task="design")

        self.root.joinpath("lib").mkdir()
        self.root.joinpath("lib/AGENTS.md").write_text(
            "## Large\n" + "An unread local instruction. " * 20 + "\n"
            "## Constraint\nRule output = text\n"
        )
        proof.write_text("Now only one line.\n")
        cfg["budget"] = 20
        registry.write_text(json.dumps(cfg))
        partial = self.scratch / "partial.json"
        repeat, _ = self.context(
            "--seen", self.receipt, "--record-seen", partial, path="lib/code.py", code=2
        )
        self.assertEqual([row["path"] for row in repeat["matches"]], ["AGENTS.md", "guide.md"])
        self.assertTrue(all(row["reused"] for row in repeat["matches"]))
        for issue in (
            "lost line anchor", "lost anchor proof.md", "changed source proof.md",
            "AGENTS.md: context budget exceeded", "lib/AGENTS.md: context budget exceeded",
            "conflict output: AGENTS.md and AGENTS.md (Task: test)",
            "conflict output: AGENTS.md and lib/AGENTS.md (Constraint)",
        ):
            self.assertIn(issue, "\n".join(repeat["issues"]))
        validated, _ = self.run_cli(("validate", "lib/code.py", "--task", "test"), code=2)
        self.assertIn("conflict output: AGENTS.md and AGENTS.md (Task: test)", validated["issues"])
        self.assertEqual(self.receipt.read_bytes(), partial.read_bytes())

        cfg.pop("budget")
        contract["kind"] = "recommendation"
        registry.write_text(json.dumps(cfg))
        retry, _ = self.context("--seen", partial, path="lib/code.py", code=2)
        texts = [row["text"] for row in retry["matches"] if "text" in row]
        for expected in ("An unread test instruction.", "Rule output = text", "Keep inputs ordered."):
            self.assertTrue(any(expected in body for body in texts))

    def test_receipt_failures_cannot_hide_guidance_or_overwrite_files(self):
        self.root.joinpath("AGENTS.md").write_text("Use the shared formatter.\n")
        full, _ = self.context("--record-seen", self.receipt)
        original = self.receipt.read_bytes()
        invalid = self.scratch / "invalid.json"
        foreign = dict(json.loads(original), root=str(self.scratch / "other-project"))
        samples = (
            None, b"[]", b'{"schema":', b" " * (512 * 1024 + 1),
            original.replace(b'"seen":[', b'"seen":["bad",'),
            original.replace(b'"seen":', b'"unknown":'),
            json.dumps(foreign).encode(),
        )
        for index, sample in enumerate(samples):
            with self.subTest(case=index):
                if sample is not None:
                    invalid.write_bytes(sample)
                response, _ = self.context("--seen", invalid)
                self.assertIn("Cannot reuse guidance.", response.pop("receipt_warning"))
                self.assertEqual(response, full)
        empty = json.loads(original)
        empty["seen"] = []
        invalid.write_text(json.dumps(empty))
        response, _ = self.context("--seen", invalid)
        self.assertEqual(response, full)

        self.context("--seen", self.receipt, "--record-seen", self.receipt, code=1)
        self.assertEqual(self.receipt.read_bytes(), original)
        self.context("--record-seen", "receipt.json", code=1)
        self.assertFalse(self.root.joinpath("receipt.json").exists())
        if sys.platform != "win32":
            outside = self.scratch / "target.json"
            link = self.scratch / "link.json"
            link.symlink_to(outside)
            self.context("--record-seen", link, code=1)
            self.assertFalse(outside.exists())
