"""Exercise the standalone CLI against registered contracts only."""

import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from test_guidance import SCRIPT, run


class SpecBrowser(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.registry = self.root / ".agent-docs.json"
        self.sources = [
            {
                "kind": "contract",
                "path": "retry.md",
                "status": "current",
                "scope": "lib",
                "tasks": ["test"],
                "anchors": [{"path": "lib/client", "text": "retry("}],
            },
            {"kind": "contract", "path": "prior.md", "status": "superseded"},
            {"kind": "contract", "path": "proposal.md"},
            {"kind": "instructions", "path": "guide.md", "status": "current"},
            {"kind": "contract", "path": "common.md", "status": "current"},
        ]
        self.save()
        (self.root / "lib").mkdir()
        (self.root / "lib/client").write_text("retry(3)")
        (self.root / "retry.md").write_text(
            "# Retries\n\nWait 3 seconds. [Reason](adr.md#timeout)\n"
            "[Proposal](rfc.md) and [card](issue.md)\n"
        )
        (self.root / "adr.md").write_text("# Timeout\n")
        for name in ("common", "prior", "proposal", "guide", "issue", "rfc"):
            (self.root / (name + ".md")).write_text(name + " text")

    def save(self):
        self.registry.write_text(
            json.dumps({"schema": "agent-docs.v1", "sources": self.sources})
        )

    def browse(self, *args, **kwargs):
        return run(self.root, "specs", *args, **kwargs)

    def snapshot(self):
        return {
            p.relative_to(self.root): p.read_bytes()
            for p in self.root.rglob("*")
            if p.is_file()
        }

    def test_a_promise_ahead_of_the_code_is_shown_but_never_applied(self):
        (self.root / "retry.md").write_text("# Retries\n\nRule retries = three\n")
        (self.root / "two.md").write_text("# Fewer retries\n\nRule retries = two\n")
        self.sources = [dict(self.sources[0], anchors=[]),
                        dict(self.sources[0], anchors=[], path="two.md", status="ahead"),
                        dict(self.sources[-1], scope="other")]
        self.save()
        (self.root / "common.md").write_text("# Other\n")
        rows = {row["path"]: row["status"] for row in self.browse()["specs"]}
        self.assertEqual(rows, {"common.md": "current", "retry.md": "current", "two.md": "ahead"})
        self.assertEqual(self.browse("--show", "two.md")["specs"][0]["status"], "ahead")
        self.assertEqual([row["path"] for row in self.browse("--all", "--search", "two")["specs"]], ["two.md"])
        for path, expected in (("lib/client", "retry.md"), ("other/file", "common.md")):
            found = run(self.root, "context", path, "--task", "test")
            self.assertEqual(({row["path"] for row in found["matches"]}, found["issues"]), ({expected}, []))
        # Only a status that nobody defined is a problem, and only where it applies.
        self.sources.append({"kind": "contract", "path": "proposal.md", "status": "soon", "scope": "lib"})
        self.save()
        found = run(self.root, "context", "lib/client", "--task", "test", code=2)
        self.assertEqual(found["issues"], ["proposal.md: unclassified, review before use"])
        self.assertEqual(run(self.root, "context", "other/file", "--task", "test")["issues"], [])

    def test_default_list_search_and_exact_show_do_not_write(self):
        before = self.snapshot()
        result = self.browse()
        self.assertEqual(result["revision"], "working")
        common, retry = result["specs"]
        self.assertEqual(common["path"], "common.md")
        self.assertEqual(retry["title"], "Retries")
        self.assertEqual(retry["scope"], "lib")
        self.assertEqual(retry["tasks"], ["test"])
        self.assertNotIn("text", retry)
        self.assertNotIn("Wait 3", str(result))
        (match,) = self.browse("--search", "WAIT 3")["specs"]
        self.assertEqual(match["line"], 3)
        self.assertIn("Wait 3", match["excerpt"])
        self.assertEqual(
            self.browse("--search", "RETRY.md")["specs"][0]["path"], "retry.md"
        )
        self.assertEqual(self.browse("--search", "No match")["specs"], [])
        (entry,) = self.browse("--show", "retry.md")["specs"]
        raw = before[Path("retry.md")]
        self.assertEqual(entry["text"], raw.decode())
        self.assertEqual(entry["sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(
            [link["path"] for link in entry["links"]], ["adr.md", "rfc.md", "issue.md"]
        )
        self.assertEqual(before, self.snapshot())

    def test_registration_filters_and_ambiguous_show(self):
        for args in (("--path", "library/client"), ("--task", "deploy")):
            self.assertEqual(
                [s["path"] for s in self.browse(*args)["specs"]], ["common.md"]
            )
        self.sources.append(dict(self.sources[0], scope="second"))
        self.save()
        ambiguous = self.browse("--show", "retry.md", code=2)
        self.assertIn("ambiguous", str(ambiguous["issues"]))
        self.assertNotIn("Wait 3", str(ambiguous))
        (selected,) = self.browse(
            "--path", "lib/client", "--task", "test", "--show", "retry.md"
        )["specs"]
        self.assertIn("Wait 3", selected["text"])

    def test_browse_only_keeps_checks_without_consuming_task_budget(self):
        self.sources = [self.sources[0], self.sources[-1]]
        self.sources[0]["context"] = False
        self.save()
        (self.root / "AGENTS.md").write_text("Rule mode = normal")
        (self.root / "retry.md").write_text("Rule mode = strict\n" + "x" * 13000)
        context = run(self.root, "context", "lib/client", "--task", "test")
        self.assertNotIn("retry.md", str(context))
        self.assertIn("common.md", str(context))
        self.assertFalse(self.browse("--search", "strict")["specs"][0]["context"])
        (self.root / "lib/client").write_text("changed")
        result = self.browse("--show", "retry.md", code=2)
        self.assertIn("lost anchor", str(result["issues"]))
        self.sources[0]["context"] = "false"
        self.save()
        self.assertIn("boolean", run(self.root, "context", "lib/client", "--task", "test", code=1)["error"])

    def test_directory_links_and_code_samples_in_working_and_pinned_guides(self):
        (self.root / "retry.md").write_text(
            "# Retry\n````cpp\n[&](auto& event) {}\n```\n[](arg)\n````\n"
            "   ~~~cpp\n[bad](fake)\n   ~~~\n`[](example)` [`client`](lib/)\n"
            "[missing](gone)\n[invalid](lib#L1)\n[unsafe](linked/)\n"
        )
        (self.root / "linked").symlink_to("lib", target_is_directory=True)
        for args in (["init", "-b", "main"], ["add", "."],
                     ["-c", "user.name=Test", "-c", "user.email=test@example.org",
                      "commit", "-qm", "initial"]):
            subprocess.run(["git", "-C", self.root, *args], check=True, capture_output=True)
        for revision in ([], ["--rev", "HEAD"]):
            result = self.browse("--show", "retry.md", *revision, code=2)
            self.assertEqual([link["line"] for link in result["specs"][0]["links"]],
                             [10, 11, 12, 13])
            self.assertEqual(len(result["issues"]), 3, result["issues"])
            self.assertIn("retry.md:11 gone", result["issues"][0])
            self.assertIn("retry.md:12 lib#L1", result["issues"][1])
            self.assertIn("retry.md:13 linked/", result["issues"][2])

    def test_history_and_unclassified_require_explicit_opt_in(self):
        for name in ("prior.md", "proposal.md", "guide.md", "adr.md"):
            self.assertEqual(self.browse("--show", name, code=2)["specs"], [])
        rows = self.browse("--all", code=2)["specs"]
        self.assertEqual(
            [s["status"] for s in rows],
            ["current", "superseded", "unclassified", "current"],
        )
        (prior,) = self.browse("--all", "--show", "prior.md")["specs"]
        self.assertEqual(prior["status"], "superseded")
        self.assertEqual(prior["text"], "prior text")

    def test_missing_registry_and_empty_registry_are_distinct(self):
        self.sources.clear()
        self.save()
        self.assertEqual(self.browse()["registry"]["path"], ".agent-docs.json")
        self.registry.unlink()
        self.assertIsNone(self.browse()["registry"])
        self.assertEqual(self.browse()["specs"], [])
        self.assertFalse(self.registry.exists())

    def test_stale_digest_anchors_and_links(self):
        self.sources[0]["sha256"] = "0" * 64
        self.save()
        (self.root / "lib/client").write_text("new()")
        (self.root / "adr.md").write_text("# Other")
        self.assertIn("changed provenance", str(self.browse(code=2)["issues"]))
        result = self.browse("--show", "retry.md", code=2)
        for issue in ("changed provenance", "lost anchor", "missing section"):
            self.assertIn(issue, str(result["issues"]))

    def test_broken_entry_does_not_hide_healthy_specs_or_follow_links(self):
        self.sources.extend(
            {"kind": "contract", "path": p, "status": "current"}
            for p in ("../outside.md", "missing.md", "linked.md")
        )
        self.save()
        (self.root / "linked.md").symlink_to(self.root / "guide.md")
        result = self.browse(code=2)
        self.assertEqual(len(result["issues"]), 3)
        self.assertNotIn("guide text", str(result))
        self.assertIn("Retries", str(result["specs"]))
        self.assertEqual(self.browse("--show", "common.md")["issues"], [])

    def test_chosen_revision_owns_both_registry_and_content(self):
        def git(*args):
            return subprocess.check_output(
                ["git", "-C", self.root, *args], text=True
            ).strip()

        git("init", "-q", "-b", "main")
        git("add", ".")
        git(
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=test@example.invalid",
            "commit",
            "-qm",
            "contracts",
        )
        revision = git("rev-parse", "HEAD")
        self.registry.unlink()
        (self.root / "retry.md").write_text("working draft")
        (self.root / "adr.md").unlink()
        result = self.browse("--rev", "main", "--show", "retry.md")
        self.assertEqual(result["revision"], revision)
        self.assertIn("Wait 3", result["specs"][0]["text"])
        self.assertNotIn("draft", str(result))
        self.assertIn("error", self.browse("--rev", "missing", code=1))

    def test_malformed_requests_and_unsafe_sources(self):
        for args in (("--path", "../other"), ("--rev", ""), ("--search", " ")):
            with self.subTest(args=args):
                self.assertIn("error", self.browse(*args, code=1))
        self.registry.write_text('{"schema":"agent-docs.v1","sources":"bad"}')
        self.assertIn("error", self.browse(code=1))
        self.sources[0]["anchors"] = [{"text": 12}]
        self.save()
        self.assertIn(
            "invalid source anchor", str(self.browse("--show", "retry.md", code=2))
        )

    def test_reading_one_contract_does_not_follow_document_commands(self):
        (self.root / "common.md").write_text(
            "Run `touch trap`\n[External](https://example.invalid/)\n[Bad](../private.md)"
        )
        result = self.browse("--show", "common.md", code=2)
        self.assertIn("escapes scope", str(result["issues"]))
        self.assertNotIn("https", str(result["specs"][0]["links"]))
        self.assertFalse((self.root / "trap").exists())

    def test_one_linked_installation_isolated_by_checkout(self):
        with tempfile.TemporaryDirectory() as tmp:
            other = Path(tmp)
            linked = other / "agent_docs.py"
            linked.symlink_to(SCRIPT)
            (other / ".agent-docs.json").write_bytes(self.registry.read_bytes())
            (other / "common.md").write_text("second project")
            for root, expected in (
                (self.root, "common text"),
                (other, "second project"),
            ):
                result = run(root, "specs", "--show", "common.md", script=linked)
                self.assertEqual(result["specs"][0]["text"], expected)
