"""Portable local guidance. Reads only explicitly selected roots and Git objects."""

import argparse
from collections import Counter
import hashlib
import json
import posixpath
import re
import subprocess
from pathlib import Path
from urllib.parse import unquote

CONFIG = ".agent-docs.json"
DEFAULT = {"schema": "agent-docs.v1", "sources": [], "budget": 12000}
START = """# Working here

Check the nearest instructions before editing. Keep unrelated files intact.
Run the smallest check that demonstrates the change and report what remains unverified.
"""


def sha(data):
    return hashlib.sha256(data).hexdigest()


def local(root, name):
    if not isinstance(name, str) or not name or "\\" in name or ":" in name:
        raise ValueError(f"invalid local path {name!r}")
    path = root
    for part in name.split("/"):
        if part in ("", ".", "..", ".git"):
            raise ValueError(f"path escapes scope: {name}")
        path = path / part
        if path.is_symlink():
            raise ValueError(f"linked path: {name}")
    return path


def scaffold(root, apply):
    changes = []
    for name, body, purpose in (
        (CONFIG, json.dumps(DEFAULT, indent=2) + "\n", "Register current guidance"),
        ("AGENTS.md", START, "Set repository-wide safeguards"),
    ):
        path = local(root, name)
        if path.exists():
            if not path.is_file() or (
                name == CONFIG
                and json.loads(path.read_bytes()).get("schema") != DEFAULT["schema"]
            ):
                changes.append({"path": name, "action": "conflict", "purpose": purpose})
            continue
        changes.append(
            {
                "path": name,
                "action": "create",
                "purpose": purpose,
                "sha256": sha(body.encode()),
            }
        )
    if apply:
        if any(item["action"] == "conflict" for item in changes):
            raise ValueError("resolve scaffold conflicts first")
        for item in changes:
            with local(root, item["path"]).open("xb") as f:
                f.write(
                    START.encode() if item["path"] == "AGENTS.md" else encoded_default()
                )
    return changes


EXCLUDE = {
    ".git",
    ".history",
    "build",
    "vendor",
    "node_modules",
    "__pycache__",
    ".cache",
    ".venv",
}
MAX_BYTES = 512 * 1024
MAX_DISCOVERY_FILES = 96
RECEIPT_SCHEMA = "agent-docs.seen.v1"
MAX_SEEN = 4096


class Sources:
    def __init__(self, root, rev):
        self.root = root
        if rev is not None and not rev.strip():
            raise ValueError("empty revision")
        self.revision = (
            self.git("rev-parse", "--verify", "--end-of-options", rev + "^{commit}")
            .decode()
            .strip()
            if rev
            else None
        )
        self.cache = {}
        self.directories = set()

    def git(self, *args):
        return subprocess.run(
            ["git", "--no-replace-objects", "-C", self.root, *args],
            check=True,
            capture_output=True,
            timeout=10,
        ).stdout

    def read(self, name, *, directory_ok=False):
        if name in self.cache:
            return self.cache[name]
        if directory_ok and name in self.directories:
            return b""
        if len(self.cache) + len(self.directories) >= 128:
            raise ValueError("source count exceeds 128")
        if EXCLUDE.intersection(name.split("/")):
            raise ValueError(f"excluded source {name}")
        # Revision reads depend solely on the selected tree.
        if self.revision:
            if (
                name.startswith("/")
                or ":" in name
                or "\\" in name
                or set(name.split("/")) & {"", ".", ".."}
            ):
                raise ValueError("invalid revision path " + name)
            entry = self.git(
                "--literal-pathspecs", "ls-tree", "-z", self.revision, "--", name
            )
            if not entry:
                return None
            mode, kind, oid = entry.split(b"\t", 1)[0].split()
            if directory_ok and kind == b"tree":
                self.directories.add(name)
                return b""
            if mode not in (b"100644", b"100755") or kind != b"blob":
                raise ValueError("not ordinary file " + name)
            if int(self.git("cat-file", "-s", oid)) > MAX_BYTES:
                raise ValueError("oversize " + name)
            raw = self.git("cat-file", "blob", oid)
        else:
            path = local(self.root, name)
            if not path.exists():
                return None
            if directory_ok and path.is_dir():
                self.directories.add(name)
                return b""
            if not path.is_file() or path.stat().st_size > MAX_BYTES:
                raise ValueError("not a bounded file " + name)
            raw = path.read_bytes()
        self.cache[name] = raw
        return raw

    def descriptor(self, name):
        raw = self.read(name)
        if raw is None:
            raise ValueError(f"missing {name}")
        return {
            "path": name,
            "sha256": sha(raw),
            "revision": self.revision or "working",
        }


def prose_lines(text):
    """Keep original line numbers. Examples are not link or heading markup."""
    fence = ""
    for line, body in enumerate(text.splitlines(), 1):
        if fence:
            if re.fullmatch(rf" {{0,3}}{fence[0]}{{{len(fence)},}}[ \t]*", body):
                fence = ""
            continue
        opening = re.match(r" {0,3}(`{3,}|~{3,})", body)
        if opening:
            fence = opening[1]
            continue
        yield line, body


def check_links(files, name, text, issues):
    links = []
    for line, body in prose_lines(text):
        body = re.sub(r"(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)", "", body)
        for target in re.findall(r"\[[^]]*\]\(([^)]+)\)", body):
            if re.match(r"^[A-Za-z]+:", target):
                continue
            relative, _, anchor = unquote(target).partition("#")
            location = f"{name}:{line}"
            try:
                if relative.startswith("/") or "\\" in relative:
                    raise ValueError("absolute or escaped path")
                path = (
                    posixpath.normpath(
                        posixpath.join(posixpath.dirname(name), relative)
                    )
                    if relative
                    else name
                )
                links.append({"path": path, "anchor": anchor, "line": line})
                raw = files.read(path, directory_ok=not anchor)
                if raw is None:
                    raise ValueError("missing link target")
                if anchor and not re.fullmatch(r"L[1-9]\d*", anchor):
                    headings = (
                        match[1] for _, heading in prose_lines(raw.decode())
                        if (match := re.match(r"^#+\s+(.+)$", heading))
                    )
                    if anchor not in [
                        re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-")
                        for h in headings
                    ]:
                        raise ValueError("missing section")
                elif anchor and int(anchor[1:]) > len(raw.splitlines()):
                    raise ValueError("lost line anchor")
            except (ValueError, OSError) as e:
                issues.append(f"{location} {target}: {e}")
    return links


def configuration(files):
    raw = files.read(CONFIG)
    cfg = DEFAULT if raw is None else json.loads(raw)
    if not isinstance(cfg, dict) or cfg.get("schema") != DEFAULT["schema"]:
        raise ValueError("unknown configuration")
    if not isinstance(cfg.get("sources"), list) or not all(
        isinstance(item, dict) for item in cfg["sources"]
    ):
        raise ValueError("invalid source list")
    for spec in cfg["sources"]:
        if "context" in spec and (
            spec.get("kind") != "contract" or not isinstance(spec["context"], bool)
        ):
            raise ValueError("context must be a boolean on a contract")
    return cfg


def target_parts(path):
    parts = path.split("/")
    if set(parts) & (EXCLUDE | {"", ".", ".."}) or "\\" in path or ":" in path:
        raise ValueError("invalid target")
    return parts


def applies(spec, path, task):
    scope = spec.get("scope", "")
    tasks = spec.get("tasks", [])
    if (
        not isinstance(scope, str)
        or not isinstance(tasks, list)
        or not all(isinstance(t, str) for t in tasks)
    ):
        raise ValueError("invalid source scope or tasks")
    if scope:
        target_parts(scope)
        if path and path != scope and not path.startswith(scope + "/"):
            return False
    return task is None or not tasks or task in tasks


def valid_anchor(anchor):
    return isinstance(anchor, dict) and all(
        isinstance(anchor.get(key), str) and anchor[key] for key in ("path", "text")
    )


def read_source(files, spec, issues, *, check=True):
    name = spec["path"]
    identity = files.descriptor(name)
    text = files.read(name).decode()
    if spec.get("sha256", identity["sha256"]) != identity["sha256"]:
        issues.append(name + ": changed provenance")
    links = []
    if check:
        for anchor in spec.get("anchors", []):
            if not valid_anchor(anchor):
                raise ValueError("invalid source anchor")
            try:
                evidence = files.descriptor(anchor["path"])
            except (ValueError, OSError) as error:
                issues.append(f"{name}: {error}")
                continue
            if anchor["text"].encode() not in files.read(anchor["path"]):
                issues.append(name + ": lost anchor " + anchor["path"])
            if anchor.get("sha256", evidence["sha256"]) != evidence["sha256"]:
                issues.append(name + ": changed source " + anchor["path"])
        links = check_links(files, name, text, issues)
    return identity, text, links


def registration(spec):
    return {
        "path": spec["path"],
        "context": spec.get("context", True),
        "scope": spec.get("scope") or ".",
        "tasks": spec.get("tasks", []),
        "status": spec.get("status", "unclassified"),
    }


def first_match(query, text):
    for line, body in enumerate(text.splitlines(), 1):
        position = body.casefold().find(query)
        if position != -1:
            start = max(0, position - 60)
            return {"line": line, "excerpt": body[start : start + 180]}
    return None


def specs(files, *, show=None, search=None, path=None, task=None, include_all=False):
    """Browse registered contracts. Only an exact selection expands the body."""
    cfg = configuration(files)
    if path is not None:
        target_parts(path)
    if search is not None and not search.strip():
        raise ValueError("empty search")
    rows, issues = [], []
    result = {
        "revision": files.revision or "working",
        "registry": files.descriptor(CONFIG)
        if files.read(CONFIG) is not None
        else None,
        "specs": rows,
        "issues": issues,
    }
    selected = []
    for spec in cfg["sources"]:
        if spec.get("kind") != "contract":
            continue
        name = spec.get("path")
        if not isinstance(name, str) or not name:
            raise ValueError("contract requires a path")
        if show is not None and name != show:
            continue
        if (include_all or spec.get("status") in ("current", "ahead")) and applies(
            spec, path, task
        ):
            selected.append(spec)

    if show is not None and len(selected) != 1:
        if not selected:
            issues.append(f"{show}: no registered contract matches these filters")
        else:
            issues.append(f"{show}: ambiguous registration, check scope and task")
        # Keep candidate scopes visible without reading an ambiguous document.
        rows.extend(registration(spec) for spec in selected)
        return result

    query = search.casefold() if search else None
    for spec in sorted(selected, key=lambda s: s["path"]):
        name = spec["path"]
        try:
            identity, text, links = read_source(
                files, spec, issues, check=show is not None
            )
        except (ValueError, OSError) as error:
            issues.append(f"{name}: {error}")
            continue
        heading = re.search(r"^# [ \t]*(.+)$", text, re.MULTILINE)
        row = registration(spec)
        row.update(
            sha256=identity["sha256"],
            title=heading[1].strip()[:160] if heading else name,
        )
        if query and query not in name.casefold():
            hit = first_match(query, text)
            if hit is None:
                continue
            row.update(hit)
        if row["status"] not in ("current", "ahead", "historical", "superseded"):
            issues.append(name + ": unclassified, review before use")
        if show is not None:
            row.update(text=text, links=links)
        rows.append(row)
    return result


def candidate_paths(files, terms, contracts, excluded):
    # Ask Git for names only. Re-read shortlisted files with the same path,
    # link, size and revision checks as context and contract browsing.
    omit = EXCLUDE | {
        "archive", "archives", "assets", "drafts", "evidence", "fixtures",
        "generated", "history", "issues", "proposals", "rfcs", "third_party",
    }
    paths = [":(glob)**/AGENTS.md", ":(glob)**/README.md", ":(glob)**/docs/**/*.md"]
    # Also allow contracts outside docs/. Keep the same Git exclusions, revision
    # and tracked-file boundary. Never interpret a registered path as a pattern.
    paths.extend(":(literal)" + name for name in sorted(contracts) if name.endswith(".md"))
    paths += [
        f":(exclude,glob,icase)**/{part}/**"
        for part in sorted(omit | {"_issues", "_rfcs", "_legacy", ".*"})
    ]
    options = ["grep", "--no-textconv", "--no-color", "-I", "-l", "-z", "-i", "-F"]
    if not files.revision and not (files.root / ".git").exists():
        options.extend(["--no-index", "--exclude-standard"])
    prefix = files.revision + ":" if files.revision else ""

    def matching_paths(queries, *, all_match=False):
        args = list(options)
        if all_match:
            args.append("--all-match")
        for query in queries:
            args.extend(["-e", query])
        if files.revision:
            args.append(files.revision)
        try:
            names = files.git(*args, "--", *paths)
        except subprocess.CalledProcessError as error:
            if error.returncode != 1:
                raise
            return set()
        return {n.decode().removeprefix(prefix) for n in names.split(b"\0") if n} - excluded

    def owner_order(name):
        return name not in contracts, name.count("/"), name

    found = matching_paths(terms)
    overflow = len(found) > MAX_DISCOVERY_FILES
    if not overflow or len(terms) == 1:
        return sorted(found, key=owner_order)[:MAX_DISCOVERY_FILES], overflow

    # Recover per-term coverage only when a combined search would drop matches.
    if len(terms) == 2:
        overlap = found & matching_paths(terms, all_match=True)
        if overlap:
            # Each overlap already covers both terms and outranks either alone.
            term_hits = [overlap]
        else:
            first = found & matching_paths(terms[:1])
            term_hits = [first, found - first]
    else:
        term_hits = [found & matching_paths((term,)) for term in terms]
    counts = Counter(name for hits in term_hits for name in hits)
    ordered = sorted(found, key=lambda name: (-counts[name], *owner_order(name)))
    # Reserve each term's strongest representative before filling by overlap.
    selected = {next(name for name in ordered if name in hits) for hits in term_hits if hits}
    for name in ordered:
        if len(selected) == MAX_DISCOVERY_FILES:
            break
        selected.add(name)
    return [name for name in ordered if name in selected], overflow


def discover(files, terms):
    """Find leads in project documentation without granting them contract status."""
    if not 1 <= len(terms) <= 5 or any(
        not t.strip() or len(t) > 100 or "\n" in t or "\r" in t for t in terms
    ):
        raise ValueError("use one to five short, single-line search terms")
    terms = list(dict.fromkeys(term.strip().casefold() for term in terms))
    registered = configuration(files)["sources"]
    contracts, excluded = set(), set()
    for spec in registered:
        name = spec.get("path")
        if not isinstance(name, str) or not name:
            raise ValueError("source requires a path")
        if spec.get("status") != "current":
            excluded.add(name)
        elif spec.get("kind") == "contract" and not EXCLUDE.intersection(name.split("/")):
            target_parts(name)
            contracts.add(name)
    shortlist, overflow = candidate_paths(files, terms, contracts, excluded - contracts)
    ranked, issues = [], []
    for name in shortlist:
        try:
            source = files.read(name)
            if source is None:
                raise ValueError("missing " + name)
            text = source.decode()
        except (ValueError, OSError) as error:
            issues.append(f"{name}: {error}")
            continue
        hits = {q: match for q in terms if (match := first_match(q, text))}
        if not hits:
            continue
        first = min(hits.values(), key=lambda m: m["line"])
        headings = re.findall(r"^#{1,6}[ \t]+(.+)$", text, re.MULTILINE)
        titles = (name + " " + " ".join(headings)).casefold()
        # Prefer topical guides to incidental mentions in a registered contract.
        folded = text.casefold()
        mentions = sum(folded.count(q) for q in hits)
        score = (
            len(hits),
            any(q in titles for q in hits),
            name in contracts,
            first["line"] <= 24 and name.count("/") <= 3,
            min(mentions, 8),
            -name.count("/"),
            -first["line"],
        )
        row = dict(path=name, terms=list(hits), **first)
        if name in contracts:
            row["registered_contract"] = True
        ranked.append((score, row))
    ranked.sort(key=lambda item: item[0], reverse=True)
    # Give other owners a chance before returning a whole directory of guides.
    best, more = {}, []
    for _, row in ranked:
        directory = posixpath.dirname(row["path"])
        if directory in best:
            more.append(row)
        else:
            best[directory] = row
    candidates = list(best.values()) + more
    candidates.sort(key=lambda row: len(row["terms"]), reverse=True)
    return {
        "revision": files.revision or "working",
        "candidates": candidates[:5],
        "truncated": overflow or len(ranked) > 5,
        "issues": issues,
    }


def read_seen(path, root):
    if not path.is_file():
        raise ValueError("receipt is missing or is not a file")
    with path.open("rb") as source:
        raw = source.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("receipt is too large")
    receipt = json.loads(raw)
    if not isinstance(receipt, dict) or receipt.get("schema") != RECEIPT_SCHEMA:
        raise ValueError("unknown receipt format")
    if receipt.get("root") != str(root):
        raise ValueError("receipt belongs to another checkout")
    keys = receipt.get("seen")
    if not isinstance(keys, list) or len(keys) > MAX_SEEN or not all(
        isinstance(key, str) and re.fullmatch(r"[0-9a-f]{64}", key) for key in keys
    ):
        raise ValueError("invalid receipt entries")
    return keys


def record_seen(path, root, prior, shown):
    parent = path.parent.resolve(strict=True)
    if any(directory.samefile(root) for directory in (parent, *parent.parents)):
        raise ValueError("store the receipt outside the checkout")
    keys = dict.fromkeys(prior)
    for key in shown:
        keys.pop(key, None)
        keys[key] = None
    receipt = {
        "schema": RECEIPT_SCHEMA,
        "root": str(root),
        "seen": list(keys)[-MAX_SEEN:],
    }
    with (parent / path.name).open("x", encoding="utf-8") as output:
        json.dump(receipt, output, separators=(",", ":"))
        output.write("\n")


def add_reused(matches, reference, line):
    if matches and matches[-1].get("reused") and all(
        matches[-1][field] == value for field, value in reference.items()
    ):
        matches[-1]["lines"].append(line)
    else:
        matches.append(dict(reference, reused=True, lines=[line]))


def context(files, path, task, *, seen=(), shown=None):
    cfg = configuration(files)
    budget = cfg.get("budget", 12000)
    if not isinstance(budget, int) or not 0 < budget <= 100000:
        raise ValueError("invalid budget")
    parts = target_parts(path)
    rules = {}
    issues = []
    matches = []
    reused = set()
    sources = []
    for i in range(len(parts)):
        name = "/".join(parts[:i] + ["AGENTS.md"])
        if files.read(name) is not None:
            sources.append(
                {
                    "path": name,
                    "scope": "/".join(parts[:i]),
                    "kind": "instructions",
                    "status": "current",
                }
            )
    sources.extend(cfg["sources"])
    for spec in sources:
        if not spec.get("context", True):
            continue
        scope = spec.get("scope", "")
        if not applies(spec, path, task):
            continue
        name = spec["path"]
        # An accepted promise that is ahead of the code isn't a rule to follow yet.
        if spec.get("status") in ("ahead", "historical", "superseded"):
            continue
        if spec.get("status") != "current":
            issues.append(name + ": unclassified, review before use")
            continue
        try:
            identity, text, _ = read_source(files, spec, issues)
            sections = re.split(r"(?m)(?=^## )", text)
            over_budget = False
            line = 1
            for section in sections:
                start = line
                line += section.count("\n")
                header = section.partition("\n")[0].removeprefix("## ").strip()
                if header.startswith("Task: ") and header[6:] != task:
                    continue
                body = section.strip()
                if not body:
                    continue
                # The display budget and receipt do not affect validation.
                for key, value in re.findall(r"(?m)^Rule ([\w.-]+) = (.+)$", section):
                    if key in rules and rules[key][0] != value:
                        issues.append(
                            f"conflict {key}: {rules[key][1]} and {name} ({header})"
                        )
                    rules[key] = (value, name)
                label = header if section.startswith("#") else "intro"
                kind = spec.get("kind", "registered source")
                specific = spec.get("tasks") or header.startswith("Task: ")
                reason = kind + (" for " + task if specific else " inherited")
                display_scope = scope or "."
                if seen or shown is not None:
                    evidence = (
                        name, identity["sha256"], start, label, scope, kind,
                        task if specific else None, body,
                    )
                    fingerprint = sha(json.dumps(evidence).encode())
                    if fingerprint in seen:
                        if fingerprint not in reused:
                            reference = dict(identity, scope=display_scope, reason=reason)
                            add_reused(matches, reference, start)
                            reused.add(fingerprint)
                        continue
                if len(section) > budget:
                    if not over_budget:
                        issues.append(name + ": context budget exceeded")
                        over_budget = True
                    budget = 0
                    continue
                budget -= len(section)
                matches.append(
                    dict(identity, section=label, scope=display_scope, reason=reason, text=body)
                )
                if shown is not None:
                    shown.append(fingerprint)
        except ValueError as error:
            issues.append(f"{name}: {error}")
    if not matches:
        issues.append("no applicable guidance")
    return {"matches": matches, "issues": issues}


def encoded_default():
    return (json.dumps(DEFAULT, indent=2) + "\n").encode()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, required=True)
    cmd = p.add_subparsers(dest="action", required=True)
    cmd.add_parser("scaffold").add_argument("--apply", action="store_true")
    lookup = cmd.add_parser("discover", help="Find possible owners in existing documentation")
    lookup.add_argument("terms", nargs="+", help="Alternative literal phrases")
    lookup.add_argument("--rev", help="Search only this Git revision")
    browse = cmd.add_parser("specs", help="List registered standing contracts")
    selection = browse.add_mutually_exclusive_group()
    selection.add_argument(
        "--show", metavar="PATH", help="Open one exact registered path"
    )
    selection.add_argument(
        "--search", metavar="TEXT", help="Find literal text in paths and bodies"
    )
    browse.add_argument("--path", help="Filter by the affected checkout path")
    browse.add_argument("--task", help="Filter by registered task")
    browse.add_argument(
        "--all",
        dest="include_all",
        action="store_true",
        help="Include historical, superseded and unclassified contracts",
    )
    browse.add_argument(
        "--rev", help="Read the registry and documents at this Git revision"
    )
    for action in ("context", "validate"):
        read = cmd.add_parser(action)
        read.add_argument("path")
        read.add_argument("--task", required=True)
        read.add_argument("--rev")
        if action == "context":
            read.add_argument(
                "--seen", type=Path, metavar="FILE", help="Reuse a prior receipt"
            )
            read.add_argument(
                "--record-seen", type=Path, metavar="NEW_FILE",
                help="Create a receipt outside the checkout",
            )
    args = p.parse_args()
    root = args.root.resolve(strict=True)
    if not root.is_dir():
        p.error("root must be a directory")
    if args.action == "scaffold":
        result = scaffold(root, args.apply)
    else:
        files = Sources(root, args.rev)
        if args.action == "discover":
            result = discover(files, args.terms)
        elif args.action == "specs":
            result = specs(
                files,
                show=args.show,
                search=args.search,
                path=args.path,
                task=args.task,
                include_all=args.include_all,
            )
        elif args.action == "validate":
            result = context(files, args.path, args.task)
        else:
            prior = []
            warning = None
            if args.seen is not None:
                try:
                    prior = read_seen(args.seen, root)
                except (ValueError, OSError, RecursionError) as error:
                    warning = f"Cannot reuse guidance. {error}"
            shown = [] if args.record_seen is not None else None
            result = context(files, args.path, args.task, seen=set(prior), shown=shown)
            if args.record_seen is not None:
                record_seen(args.record_seen, root, prior, shown)
            if warning is not None:
                result["receipt_warning"] = warning
        if result["issues"]:
            print(json.dumps(result))
            raise SystemExit(2)
    print(json.dumps(result))


if __name__ == "__main__":
    try:
        main()
    except (
        ValueError,
        OSError,
        KeyError,
        TypeError,
        subprocess.SubprocessError,
    ) as error:
        print(json.dumps({"error": str(error)}))
        raise SystemExit(1)
