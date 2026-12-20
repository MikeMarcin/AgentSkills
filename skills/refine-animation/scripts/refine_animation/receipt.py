"""Recheck an exact selection under the consumer's current policy, before reading."""
from datetime import datetime, timezone
import re

from . import Refusal, digest, require
from .exchange import GRANT, bind, check_bytes, timestamp


def permission(profile, query, take, resolve):
    """The trusted consumer resolves evidence for this principal, take and use."""
    require((query["project"], query["audience"]) == (profile.project, profile.audience),
            "scope-mismatch")
    uses = set(query["uses"]) | {"list", "read", "store"}
    grants = []
    for use in sorted(uses):
        grant = resolve(profile, take, use)
        require(GRANT.is_valid(grant), "missing-grant:" + use)
        require(grant["artifact_sha256"] == take["source"]["sha256"]
                and grant["project"] == profile.project and grant["audience"] == profile.audience
                and grant["use"] == use, "grant-scope:" + use)
        require(grant["decision"] == "allow", "denied:" + use)
        require(timestamp(grant["valid_until"]) > datetime.now(timezone.utc), "expired:" + use)
        grants.append(grant)
    require(len({g["policy_revision"] for g in grants}) == 1, "conflicting-grant")
    return grants


def verify(profile, receipt, expected_digest, resolve, *, derive=False):
    """expected_digest comes from the consumer's separate immutable receipt index."""
    require(digest(receipt) == expected_digest, "receipt-mismatch")
    timestamp(receipt.get("acquired_at"))
    query, results, checkout = (receipt[k] for k in ("query", "results", "checkout"))
    bind(query, results, checkout)
    require(checkout["state"] == "pending", "blocked-checkout")
    require(receipt["selection"] == dict(profile=profile.fingerprint, query=digest(query),
                                          results=digest(results)), "selection-mismatch")
    if derive:
        require("derive" in query["uses"], "derive-required")
    grants = permission(profile, query, checkout["take"], resolve)
    require(grants == sorted(checkout["grants"], key=lambda g: g["use"]), "stale-grants")
    return checkout["take"]


def reopen(profile, receipt, expected_digest, resolve, read_staged):
    take = verify(profile, receipt, expected_digest, resolve, derive=True)
    data = read_staged(profile, expected_digest)
    check_bytes(take["source"], data)
    return data


def local_read(profile, expected_digest):
    require(re.fullmatch(r"[0-9a-f]{64}", expected_digest), "receipt-mismatch")
    path = profile.scratch / (expected_digest + ".source")
    try:
        require(path.resolve() == path and path.is_file(), "missing-original")
        return path.read_bytes()
    except OSError:
        raise Refusal("missing-original") from None
