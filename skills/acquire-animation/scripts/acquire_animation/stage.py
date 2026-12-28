"""Stage one authorized, rechecked original without overwriting an earlier selection."""
from datetime import datetime, timezone
import os
import tempfile

from . import VERSION, Refusal, decode, digest, encode, require
from .exchange import bind, check_bytes
from .receipt import permission, verify
from .search import search


def discard(path):
    """Return whether the file is gone."""
    try:
        os.unlink(path)
    except FileNotFoundError:
        pass
    except OSError:
        return False
    return True


def install(profile, key, raw):
    root = profile.scratch
    require(root.resolve() == root and root.is_dir(), "invalid-scratch")
    target = root / (key + ".source")
    created = []  # Only files that this call made. An earlier target never enters.
    reason, cleared = "staging-failed", True
    try:
        descriptor, temporary = tempfile.mkstemp(dir=root)
        created.append(temporary)
        with open(descriptor, "wb") as stream:
            stream.write(raw)
        try:
            os.link(temporary, target)
        except OSError:
            # A network disk can make the link and still report a failure.
            if target.exists() and target.samefile(temporary):
                created.append(target)
            raise
        created.append(target)
        os.unlink(temporary)
        reason = None
    except FileExistsError:
        reason = "already-staged"
    except OSError:
        pass
    finally:
        if reason:  # Also after an interrupt, which then continues.
            cleared = all([discard(path) for path in reversed(created)])
    if reason:
        raise Refusal(reason if cleared else "cleanup-failed")


def stage(profile, query, results, selection, take_id, revision, *,
          providers, visible, resolve, read_original):
    """On refusal no usable bytes are installed. Hidden identities never enter errors.

    Only "cleanup-failed" means that this call's bytes may still be in scratch.
    """
    bind(query, results)
    current, key = search(profile, query, providers, visible)
    require(current["coverage"] != "unavailable", "catalog-unavailable")
    require(current["snapshot"] == results["snapshot"], "stale-snapshot")
    require(key == selection and current == results, "selection-mismatch")
    hit = next((h for h in current["hits"] if h["take"]["take_id"] == take_id
                and h["take"]["revision"] == revision), None)
    require(hit is not None and hit["availability"] in ("cached", "online"), "unavailable-selection")
    take = hit["take"]
    grants = permission(profile, query, take, resolve)
    checkout = dict(contract=VERSION, kind="checkout", request_id=query["request_id"],
                    snapshot=current["snapshot"], take=take, grants=grants,
                    state="pending", reason="awaiting-owner", staged=take["source"])
    bind(query, current, checkout)
    receipt = decode(encode(dict(query=query, results=current, selection=selection, checkout=checkout,
                                 acquired_at=datetime.now(timezone.utc).isoformat())))
    fingerprint = digest(receipt)
    failed = False
    try:
        raw = read_original(profile, decode(encode(take)))
    except OSError:
        failed = True
    require(not failed, "read-failed")
    check_bytes(receipt["checkout"]["staged"], raw)
    verify(profile, receipt, fingerprint, resolve)
    install(profile, fingerprint, raw)
    return receipt, fingerprint


def blocked(query, results, take, refusal_grant):
    """For a still-visible selection, carry the curator's denial without staged bytes."""
    require(refusal_grant["decision"] in ("deny", "unknown")
            and refusal_grant["use"] in set(query["uses"]) | {"read", "store", "list"},
            "invalid-refusal")
    record = dict(contract=VERSION, kind="checkout", request_id=query["request_id"],
                  snapshot=results["snapshot"], take=take, grants=[refusal_grant],
                  state="blocked", reason="not-authorized:" + refusal_grant["use"])
    bind(query, results, record)
    return record
