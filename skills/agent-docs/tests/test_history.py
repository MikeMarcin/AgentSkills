"""Only local Git LFS objects in a private throw-away repository."""

import hashlib
import io
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import history


@unittest.skipUnless(shutil.which("git-lfs"), "local Git LFS required")
class History(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.root = self.base / "author"
        self.remote = self.base / "origin.git"
        self.cache = self.base / "cache"
        self.policy = self.base / "policy.json"
        self.root.mkdir()
        self.cache.mkdir(mode=0o700)
        self.git("init", "-b", "main")
        self.git("init", "--bare", "-b", "main", self.remote)
        self.git("lfs", "install", "--local")
        self.git("remote", "add", "origin", self.remote)
        (self.root / ".gitattributes").write_text(
            ".history/volumes/*.zip filter=lfs diff=lfs merge=lfs -text\n"
        )
        (self.root / "AGENTS.md").write_text("Current control rule.\n")
        self.term = secrets.token_hex(16)
        self.raw = ("receiver sparse changes 2048 " + self.term + "\n").encode()
        for i in range(4):
            (self.root / f"trial-{i}.txt").write_bytes(self.raw if not i else b"x" * 56)
        self.commit("Initial evidence")
        self.rev = self.git("rev-parse", "HEAD").strip()
        self.records = [
            dict(
                id=f"record:lab/case-{i}@1",
                path=f"trial-{i}.txt",
                revision=self.rev,
                status="historical",
                approved=True,
                pending=False,
                resolved=True,
                sensitive=False,
                scope="synthetic only",
                conditions="local",
                links=[],
                supersession=None,
                project="lab",
                access="team" if i < 3 else "other",
                period="one" if i < 2 else "two",
                sha256=history.sha((self.root / f"trial-{i}.txt").read_bytes()),
            )
            for i in range(4)
        ]
        self.config = dict(
            schema="curator.seal.v1", max_bytes=100, generation=1, records=self.records
        )
        self.seal()
        self.commit("Catalog and LFS pointers")
        self.git("push", "origin", "main")
        self.other = self.clone("reader")

    def seal(self):
        self.policy.write_text(json.dumps(self.config))
        self.report = self.cli(self.root, "seal", self.policy)

    def git(self, *args, root=None):
        r = subprocess.run(
            [
                "git",
                "-c",
                "user.name=Fixture",
                "-c",
                "user.email=test@example.invalid",
                "-C",
                root or self.root,
                *args,
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        return r.stdout

    def clone(self, name):
        dest = self.base / name
        self.git(
            "-c",
            "lfs.fetchexclude=.history/volumes/**",
            "clone",
            "--no-local",
            self.remote,
            dest,
        )
        self.git("lfs", "install", "--local", root=dest)
        for path in (dest / ".history/volumes").glob("*"):
            self.assertTrue(path.read_bytes().startswith(b"version https://git-lfs"))
        return dest

    def commit(self, label):
        self.git("add", "--", ".")
        self.git("commit", "-m", label)

    def cli(self, root, *args, code=0):
        r = subprocess.run(
            [sys.executable, SCRIPTS / "history.py", "--root", root, *args],
            capture_output=True,
            text=True,
        )
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        return json.loads(r.stdout)

    def search(self, root, *args, code=0):
        return self.cli(
            root,
            "search",
            "--project",
            "lab",
            "--access",
            "team",
            "--cache",
            self.cache,
            "--bytes",
            "1000000",
            *args,
            code=code,
        )

    def test_search(self):
        self.assertEqual(len(self.report["volumes"]), 4)
        cost = self.cli(
            self.other, "search", "--project", "lab", "--access", "team", code=2
        )
        self.assertFalse(cost["complete"])
        results = self.search(self.other, "--query", "receiver 2048")
        self.assertEqual(results["matches"][0]["text"].encode(), self.raw)
        self.assertEqual(len(self.search(self.other)["matches"]), 3)
        self.config.update(generation=2, max_bytes=200)
        self.seal()
        self.assertEqual(len(self.report["volumes"]), 3)
        for selector in (
            ("--key", self.records[0]["id"]),
            ("--path", "trial-0.txt", "--revision", self.rev),
        ):
            self.assertEqual(
                self.search(self.root, *selector)["matches"][0]["text"].encode(),
                self.raw,
            )
        self.assertEqual(len(list((self.root / ".history/volumes").glob("*"))), 7)
        for path in self.cache.iterdir():
            if path.is_file():
                path.write_bytes(b"broken")
        self.assertFalse(self.search(self.other, code=2)["complete"])

    def test_unsafe(self):
        raw = io.BytesIO()
        with zipfile.ZipFile(raw, "w") as out:
            out.writestr("../escaped", "body")
        data = raw.getvalue()
        with self.assertRaises(ValueError):
            history.unpack(
                self.root, data, history.sha(data), dict(bytes=len(data), count=1)
            )
        self.assertFalse((self.base / "escaped").exists())
        (self.root / "trial-0.txt").write_text("changed")
        self.cli(self.root, "seal", self.policy, code=1)
