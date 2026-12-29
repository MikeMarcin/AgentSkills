"""Exercise candidate discovery separately from the contract browser."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from test_guidance import SCRIPT, run

sys.path.insert(0, str(SCRIPT.parent))
from agent_docs import Sources, discover


class Discovery(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def git(self, *args):
        return subprocess.check_output(
            ["git", "-C", self.root, *args], text=True, stderr=subprocess.PIPE
        ).strip()

    def flood(self, directory, body):
        for i in range(100):
            self.write(f"{directory}/{i:03}/README.md", body)

    def test_overflow_keeps_the_unique_strongest_guide(self):
        self.flood("examples-a", "Record an allocation receipt.")
        self.flood("examples-b", "Replay the transaction later.")
        owner = "engine/deep/runtime/docs/ledger.md"
        self.write(owner, "# Ledger\nIssue a receipt.\nThen replay the transaction.")
        self.assertFalse((self.root / ".agent-docs.json").exists())
        before = sorted(self.root.rglob("*"))
        for terms in (
            ("receipt", "transaction"),
            ("receipt", "transaction", "absent operation"),
            ("TRANSACTION", "absent operation", "receipt", "Receipt"),
        ):
            with self.subTest(terms=terms):
                result = run(self.root, "discover", *terms)
                self.assertEqual(result, run(self.root, "discover", *terms))
                self.assertTrue(result["truncated"])
                hit = result["candidates"][0]
                self.assertEqual(hit["path"], owner)
                self.assertCountEqual(hit["terms"], ["receipt", "transaction"])
                self.assertNotIn("registered_contract", hit)
        files = Sources(self.root, None)
        with patch.object(files, "git", wraps=files.git) as git:
            discover(files, ["receipt", "transaction"])
        self.assertEqual(git.call_count, 2)
        self.assertIn("--all-match", git.call_args.args)
        self.assertEqual(run(self.root, "discover", "absent operation")["candidates"], [])
        self.assertEqual(before, sorted(self.root.rglob("*")))

    def test_overflow_keeps_separate_alternatives_and_bounds_reads(self):
        self.flood("examples", "Read the manual for this step.")
        alternatives = ("idempotency", "refund", "renewal", "chargeback")
        guides = {}
        for i, term in enumerate(alternatives):
            path = f"payments/deep/service/docs/guide-{i}.md"
            self.write(path, f"# {term.upper()}\nUse the payments service.")
            guides[term] = path
        for term in alternatives[:2]:
            with self.subTest(term=term):
                result = run(self.root, "discover", "manual", term)
                self.assertEqual(result["candidates"][0]["path"], guides[term])
                self.assertEqual(result["candidates"][0]["terms"], [term])
        for terms, grep_calls, expected_reads in (
            (("manual", *alternatives), 6, 96),
            (("manual", alternatives[0]), 3, 96),
            (("manual", "MANUAL"), 1, 96),
            (alternatives, 1, 4),
        ):
            with self.subTest(terms=terms):
                files = Sources(self.root, None)
                with patch.object(files, "git", wraps=files.git) as git, patch.object(
                    files, "read", wraps=files.read
                ) as read:
                    result = discover(files, terms)
                self.assertEqual(git.call_count, grep_calls)
                self.assertTrue(all(
                    call.args[0] == "grep" and "-l" in call.args for call in git.call_args_list
                ))
                reads = [
                    call.args[0] for call in read.call_args_list if call.args[0] != ".agent-docs.json"
                ]
                self.assertEqual(len(reads), expected_reads)
                self.assertEqual(len(set(reads)), expected_reads)
                for term in alternatives:
                    self.assertEqual(guides[term] in reads, term in terms)
                self.assertLessEqual(len(result["candidates"]), 5)

    def test_snapshot_without_registry_is_bounded_and_read_only(self):
        for i in range(9):
            self.write(f"apps/{i}/README.md", "Duplicate request")
        owner = "lib/payments/docs/retry.md"
        self.write(owner, "# Idempotency\nDuplicate requests share an ID.")
        before = sorted(self.root.rglob("*"))
        self.assertEqual(run(self.root, "specs")["specs"], [])
        terms = ["double charge", "IDEMPOTENCY", "duplicate request"]
        result = run(self.root, "discover", *terms)
        self.assertEqual(result, run(self.root, "discover", *terms))
        self.assertEqual(len(result["candidates"]), 5)
        self.assertTrue(result["truncated"])
        self.assertEqual(result["candidates"][0], {
            "path": owner, "terms": ["idempotency", "duplicate request"],
            "line": 1, "excerpt": "# Idempotency",
        })
        self.assertEqual(before, sorted(self.root.rglob("*")))

    def test_git_revision_ignores_working_files_and_retired_guidance(self):
        self.git("init", "-b", "main")
        self.write("lib/AGENTS.md", "Use a receipt ID")
        for folder in ("archive", "build", "vendor", "_rfcs", ".build", "fixtures"):
            self.write(f"{folder}/lib/README.md", "receipt ID")
        self.write("docs/retired.md", "receipt ID")
        self.write(".agent-docs.json", json.dumps({
            "schema": "agent-docs.v1",
            "sources": [{"kind": "contract", "status": "historical", "path": "docs/retired.md"}],
        }))
        self.git("add", ".")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.org",
                 "commit", "-qm", "initial")
        self.write("lib/AGENTS.md", "Use a transaction key")
        self.write("other/README.md", "receipt ID")
        before = self.git("status", "--porcelain")
        pinned = run(self.root, "discover", "receipt ID", "--rev", "HEAD")
        self.assertEqual(pinned["revision"], self.git("rev-parse", "HEAD"))
        self.assertEqual([c["path"] for c in pinned["candidates"]], ["lib/AGENTS.md"])
        self.assertEqual(run(self.root, "discover", "receipt ID")["candidates"], [])
        self.assertEqual(len(run(self.root, "discover", "transaction key")["candidates"]), 1)
        self.assertEqual(run(self.root, "specs")["specs"], [])
        self.assertEqual(before, self.git("status", "--porcelain"))

    def test_symlinked_skill_keeps_consumers_and_link_targets_separate(self):
        link = self.root / "one/.agents/skills/agent-docs"
        guide = "library/deep/feature/docs/guide.md"
        first = self.write(f"one/{guide}", "# First owner")
        self.write(f"two/{guide}", "# Second owner")
        try:
            link.parent.mkdir(parents=True)
            link.symlink_to(SCRIPT.parents[1], target_is_directory=True)
            second_link = self.root / "two/.agents/skills/agent-docs"
            second_link.parent.mkdir(parents=True)
            second_link.symlink_to(SCRIPT.parents[1], target_is_directory=True)
            (self.root / "two/docs").symlink_to(first.parent, target_is_directory=True)
        except OSError:
            self.skipTest("file and directory symlinks unavailable")
        for name in ("one", "two"):
            self.flood(f"{name}/examples", "A manual for a separate task.")
        for name, expected in (("one", "First"), ("two", "Second")):
            with self.subTest(name=name):
                script = self.root / name / ".agents/skills/agent-docs/scripts/agent_docs.py"
                exact = run(self.root / name, "discover", "owner", script=script)
                self.assertEqual(exact["candidates"], [{
                    "path": guide, "terms": ["owner"], "line": 1, "excerpt": f"# {expected} owner",
                }])
                result = run(self.root / name, "discover", "manual", "owner", script=script)
                lead = result["candidates"][0]
                self.assertEqual(lead["excerpt"], f"# {expected} owner")
                self.assertEqual(lead["path"], guide)

    def test_literals_and_bounds(self):
        self.write("docs/calls.md", "prefix\n" + "x" * 900 + "a.b" + "y" * 900)
        self.assertFalse(run(self.root, "discover", "a.*b")["candidates"])
        hit, = run(self.root, "discover", "a.b")["candidates"]
        self.assertEqual(hit["line"], 2)
        self.assertIn("a.b", hit["excerpt"])
        self.assertLessEqual(len(hit["excerpt"]), 180)
        for terms in ([" "], ["x\ny"], ["x" * 101], list("abcdef")):
            self.assertIn("error", run(self.root, "discover", *terms, code=1))

    def test_one_directory_cannot_hide_another_owner(self):
        for i in range(8):
            self.write(f"app/docs/page{i}.md", "# Receipt details\nReceipt ID")
        self.write("library/docs/core.md", "Keep the receipt ID on retry.")
        rows = run(self.root, "discover", "receipt")["candidates"]
        self.assertIn("library/docs/core.md", {r["path"] for r in rows})

    def test_excess_matches_are_reported(self):
        for i in range(100):
            self.write(f"example{i}/README.md", "Receipt ID")
        result = run(self.root, "discover", "receipt")
        self.assertTrue(result["truncated"])
        self.assertEqual(len(result["candidates"]), 5)

    def test_current_contract_survives_shortlist_without_promoting_drafts(self):
        for i in range(100):
            self.write(f"example{i}/README.md", "Receipts")
        contract = "lib/terms/receipt[1].md"
        self.write(contract, "Receipts")
        self.write("lib/terms/receipt1.md", "Receipts and refund")
        self.write("docs/proposal.md", "Receipts and refund")
        self.write("docs/proposals/idea.md", "Receipts and refund")
        self.write("vendor/guide.md", "Receipts and refund")
        self.write(".agent-docs.json", json.dumps({
            "schema": "agent-docs.v1",
            "sources": [
                {"kind": "contract", "status": "current", "path": contract, "context": False},
                {"kind": "contract", "path": "docs/proposal.md"},
                {"kind": "contract", "path": "vendor/guide.md", "status": "current"},
            ],
        }))
        result = run(self.root, "discover", "receipts", "refund")
        self.assertTrue(result["truncated"])
        self.assertEqual(result["candidates"][0]["path"], contract)
        self.assertTrue(result["candidates"][0]["registered_contract"])
        self.assertFalse(run(self.root, "discover", "refund")["candidates"])

    def test_topic_in_heading_beats_incidental_contract_mention(self):
        self.write("docs/scheduling.md", "No guarantees about billing.")
        self.write("lib/docs/guide.md", "# Billing\nIssue a receipt.")
        self.write(".agent-docs.json", json.dumps({
            "schema": "agent-docs.v1",
            "sources": [{"kind": "contract", "status": "current", "path": "docs/scheduling.md"}],
        }))
        topic, incidental = run(self.root, "discover", "billing")["candidates"]
        self.assertEqual(topic["path"], "lib/docs/guide.md")
        self.assertTrue(incidental["registered_contract"])

    def test_revision_owns_registration_and_a_stronger_lead_still_wins(self):
        self.git("init", "-b", "main")
        self.flood("examples", "Refund")
        owner = "lib/payments/service/docs/guide.md"
        self.write(owner, "Receipt refund")
        self.write("docs/a.md", "Receipt")
        self.write("docs/z.md", "Receipt")
        registry = self.write(".agent-docs.json", json.dumps({
            "schema": "agent-docs.v1",
            "sources": [{"kind": "contract", "status": "current", "path": "docs/z.md"}],
        }))
        self.git("add", ".")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.org",
                 "commit", "-qm", "initial")
        registry.unlink()
        self.write(owner, "Return renewed subscriptions")
        before = self.git("status", "--porcelain")
        current = run(self.root, "discover", "receipt", "refund")["candidates"]
        pinned = run(self.root, "discover", "receipt", "refund", "--rev", "HEAD")["candidates"]
        self.assertEqual(pinned[0]["path"], owner)
        self.assertTrue(pinned[1]["registered_contract"])
        self.assertEqual(pinned[1]["path"], "docs/z.md")
        self.assertNotIn(owner, {row["path"] for row in current})
        self.assertFalse(any("registered_contract" in row for row in current))
        self.assertEqual(before, self.git("status", "--porcelain"))
