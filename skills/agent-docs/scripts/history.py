"""Curator archive rehearsal. Sealing and fetching are explicit. Never deletes source files."""

import argparse
import io
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile
import time
import zipfile
import zlib

from agent_docs import local, sha
from curator import require

CATALOG = ".history/catalog.json"
LIMIT = 16 * 1024 * 1024
FORMAT = "curator.zip.v1"


def encode(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":")).encode()


def git(root, *argv, input=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return subprocess.run(
        ["git", "--no-replace-objects", "-C", root, *argv],
        capture_output=True,
        check=True,
        input=input,
        env=env,
        timeout=60,
    ).stdout


def immutable(path, data):
    require(not path.is_symlink(), "linked file")
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        require(path.read_bytes() == data, "immutable bytes differ")
    else:
        with path.open("xb") as stream:
            stream.write(data)


def catalog(root):
    path = local(root, CATALOG)
    data = (
        json.loads(path.read_bytes())
        if path.exists()
        else dict(schema="curator.catalog.v1", volumes={}, routes={}, aliases={})
    )
    require(data["schema"] == "curator.catalog.v1", "unknown catalog")
    return data


def pointer(oid):
    require(re.fullmatch("[0-9a-f]{64}", oid), "bad volume identity")
    return ".history/volumes/" + oid + ".zip"


def alias(item):
    return sha(encode([item["path"], item["revision"]]))


def groups(root, policy):
    require(policy["schema"] == "curator.seal.v1", "unknown seal policy")
    limit = policy["max_bytes"]
    require(0 < limit <= LIMIT and policy["records"], "invalid rotation rule")
    seen = set()
    batches = []
    boundary = None
    size = 0
    for entry in sorted(
        policy["records"],
        key=lambda e: (e["project"], e["access"], e["period"], e["id"]),
    ):
        require(
            entry["status"] == "historical"
            and entry["approved"] is True
            and entry["pending"] is False
            and entry["resolved"] is True
            and entry["sensitive"] is False,
            "ineligible evidence",
        )
        require(
            re.fullmatch(r"record:[\w.-]+/[\w.-]+@[\w.-]+", entry["id"])
            and entry["id"] not in seen,
            "ambiguous version",
        )
        seen.add(entry["id"])
        name = entry["path"]
        require(
            not name.startswith(".")
            and name.endswith((".md", ".txt", ".json"))
            and Path(name).name != "AGENTS.md",
            "expected historical text",
        )
        path = local(root, name)
        require(path.stat().st_size <= limit, "oversize record, defer separately")
        raw = path.read_bytes()
        require(sha(raw) == entry["sha256"], "source changed")
        require(
            re.fullmatch("[a-f0-9]{40}|[a-f0-9]{64}", entry["revision"]),
            "pin original revision",
        )
        require(
            git(root, "cat-file", "blob", entry["revision"] + ":" + name) == raw,
            "source revision mismatch",
        )
        key = tuple(entry[k] for k in ("project", "access", "period"))
        if key != boundary or size + len(raw) > limit or len(batches[-1]) >= 256:
            batches.append([])
            boundary = key
            size = 0
        batches[-1].append((dict(entry, size=len(raw)), raw))
        size += len(raw)
    return batches


def pack(batch, generation):
    data = io.BytesIO()
    members = [item for item, _ in batch]
    manifest = encode(dict(schema=FORMAT, generation=generation, members=members))
    with zipfile.ZipFile(data, "w") as archive:
        for name, raw in [("manifest.json", manifest)] + [
            (str(i), b) for i, (_, b) in enumerate(batch)
        ]:
            info = zipfile.ZipInfo(name)
            info.external_attr = (stat.S_IFREG | 0o600) << 16
            archive.writestr(info, raw, compress_type=zipfile.ZIP_DEFLATED)
    return data.getvalue()


def unpack(root, raw, oid, meta):
    require(
        sha(raw) == oid and len(raw) == meta["bytes"] <= LIMIT * 2, "damaged volume"
    )
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        infos = archive.infolist()
        require(
            len(infos) <= 257
            and [i.filename for i in infos]
            == ["manifest.json"] + [str(i) for i in range(meta["count"])],
            "unexpected members",
        )
        require(
            sum(i.file_size for i in infos) <= LIMIT + 1024 * 1024
            and all(
                stat.S_ISREG(i.external_attr >> 16)
                and i.compress_type == zipfile.ZIP_DEFLATED
                for i in infos
            ),
            "unsafe expansion",
        )
        manifest = json.loads(archive.read(infos[0]))
        entries = manifest["members"]
        require(
            meta["format"] == manifest["schema"] == FORMAT
            and len(entries) == len(infos) - 1,
            "wrong manifest",
        )
        result = {}
        names = set()
        for index, item in enumerate(entries):
            local(root, item["path"])
            name = item["path"].casefold()
            require(
                not name.startswith(".")
                and name not in names
                and item["id"] not in result,
                "duplicate or hidden destination",
            )
            names.add(name)
            require(
                all(item[k] == meta[k] for k in ("project", "access", "period")),
                "audience mismatch",
            )
            body = archive.read(str(index))
            require(
                len(body) == item["size"] and sha(body) == item["sha256"],
                "member digest mismatch",
            )
            result[item["id"]] = (item, body)
        return result


def seal(root, policy):
    index = catalog(root)
    previous = encode(index)
    pending = {}
    for batch in groups(root, policy):
        raw = pack(batch, policy["generation"])
        oid = sha(raw)
        meta = {k: batch[0][0][k] for k in ("project", "access", "period")}
        meta.update(
            bytes=len(raw),
            count=len(batch),
            format=FORMAT,
            codec="deflate-" + zlib.ZLIB_RUNTIME_VERSION,
        )
        unpack(root, raw, oid, meta)
        index["volumes"][oid] = meta
        for record, _ in batch:
            key = record["id"]
            stamp = sha(encode(record))
            require(
                index["routes"].get(key, {}).get("identity", stamp) == stamp,
                "version changed",
            )
            require(index["aliases"].get(alias(record), key) == key, "ambiguous alias")
            index["routes"][key] = dict(volume=oid, identity=stamp)
            index["aliases"][alias(record)] = key
        pending[oid] = raw
    for oid, raw in pending.items():
        name = pointer(oid)
        require(
            git(root, "check-attr", "filter", "--", name).strip().endswith(b": lfs"),
            "configure LFS for volume paths first",
        )
        immutable(local(root, name), raw)
    if previous != encode(index):
        path = local(root, CATALOG)
        immutable(local(root, ".history/catalogs/" + sha(previous) + ".json"), previous)
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
            out.write(encode(index))
        os.replace(out.name, path)
    return dict(
        volumes=list(pending),
        bytes=sum(map(len, pending.values())),
        catalog_bytes=len(encode(index)),
    )


def fetch(root, cache, oid, meta):
    require(
        cache and cache.is_dir() and not cache.is_relative_to(root),
        "use a private cache outside checkout",
    )
    path = local(cache, sha(encode([meta["project"], meta["access"], oid])))
    if path.exists():
        raw = path.read_bytes()
    else:
        name = pointer(oid)
        data = local(root, name).read_bytes()
        if data.startswith(b"version https://git-lfs.github.com/spec/v1"):
            require(
                data.splitlines()[1:]
                == [
                    b"oid sha256:" + oid.encode(),
                    b"size " + str(meta["bytes"]).encode(),
                ],
                "wrong pointer",
            )
            # A command-line lfs.storage override also reaches local transfer agents.
            # Use a disposable repository with its own ordinary LFS storage.
            origin = Path(git(root, "remote", "get-url", "origin").decode().strip())
            require(
                origin.is_absolute() and origin.is_dir(),
                "rehearsal needs a local origin",
            )
            with tempfile.TemporaryDirectory(dir=cache) as scratch:
                git(scratch, "init", "-q")
                git(scratch, "remote", "add", "origin", str(origin))
                raw = git(scratch, "lfs", "smudge", "--", name, input=data)
        else:
            raw = data
    result = unpack(root, raw, oid, meta)
    immutable(path, raw)
    return result


def retrieve(root, project, access, cache, query="", key=None, budget=0):
    index = catalog(root)
    selected = {}
    for identity, ref in index["routes"].items():
        meta = index["volumes"][ref["volume"]]
        if meta["project"] != project or meta["access"] != access:
            continue
        if key and key not in (identity, identity.split("@")[0]):
            continue
        selected.setdefault(ref["volume"], []).append(identity)
    rows = {}
    errors = {}
    cost = 0
    for oid, ids in selected.items():
        meta = index["volumes"][oid]
        cost += meta["bytes"]
        if cost > budget:
            errors[oid] = "outside explicit byte budget"
            continue
        try:
            data = fetch(root, cache, oid, meta)
            for identity in ids:
                item, body = data[identity]
                require(
                    sha(encode(item)) == index["routes"][identity]["identity"],
                    "wrong record version",
                )
                if all(
                    term in (body.decode() + " " + encode(item).decode()).casefold()
                    for term in query.casefold().split()
                ):
                    rows[identity] = (item, body)
        except (
            ValueError,
            KeyError,
            IndexError,
            TypeError,
            zipfile.BadZipFile,
            OSError,
            subprocess.SubprocessError,
            zlib.error,
        ) as e:
            errors[oid] = str(e)
    return rows, dict(
        estimated_bytes=cost, unsearched=errors, complete=not errors and bool(selected)
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    cmd = parser.add_subparsers(dest="action", required=True)
    seal_cmd = cmd.add_parser("seal")
    seal_cmd.add_argument("policy", type=Path)
    read = cmd.add_parser("search")
    for opt in ("project", "access"):
        read.add_argument("--" + opt, required=True)
    read.add_argument("--query", default="")
    read.add_argument("--key")
    read.add_argument("--path")
    read.add_argument("--revision")
    read.add_argument("--cache", type=Path)
    read.add_argument("--bytes", type=int, default=0)
    a = parser.parse_args()
    root = a.root.resolve(strict=True)
    start = time.monotonic()
    if a.action == "seal":
        result = seal(root, json.loads(a.policy.read_bytes()))
    else:
        if a.path:
            a.key = catalog(root)["aliases"][
                alias(dict(path=a.path, revision=a.revision))
            ]
        rows, result = retrieve(
            root,
            a.project,
            a.access,
            a.cache.resolve() if a.cache else None,
            a.query,
            a.key,
            a.bytes,
        )
        result["matches"] = [
            dict(record=item, text=body.decode()) for item, body in rows.values()
        ]
    print(json.dumps(dict(result, seconds=time.monotonic() - start)))
    if not result.get("complete", True):
        raise SystemExit(2)


if __name__ == "__main__":
    try:
        main()
    except (
        ValueError,
        KeyError,
        TypeError,
        zipfile.BadZipFile,
        OSError,
        subprocess.SubprocessError,
    ) as e:
        print(json.dumps(dict(error=str(e), complete=False)))
        raise SystemExit(1)
