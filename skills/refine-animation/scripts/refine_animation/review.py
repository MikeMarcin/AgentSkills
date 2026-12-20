"""Bind comparison bytes, viewing scope and proof tier to a consumer-owned verdict."""
from . import VERSION, digest, require
from .exchange import artifact, check_bytes, validate


def comparison(request_id, context, files):
    """files maps stable logical names to bytes. Revisions are content-addressed."""
    core = ("candidate", "control", "recipe")
    require(all(context.get(k) for k in ("project", "audience", "tier", "presentation")), "missing-context")
    require(all(k in files for k in core) and len(files) > len(core), "missing-evidence")

    def item(name):
        return artifact(name, digest(files[name]), files[name])

    review = dict(contract=VERSION, kind="review", request_id=request_id, decision="pending",
                  tier=context["tier"], context_sha256=digest(context),
                  evidence=[item(k) for k in sorted(files) if k not in core],
                  **{k: item(k) for k in core})
    return validate(review, "review")


def decide(review, context, files, required_tier, verdict_ref, resolve):
    """resolve must verify reviewer authority, completeness and the original fingerprint."""
    validate(review, "review")
    require(review["decision"] == "pending", "pending-review-required")
    require(review["tier"] == required_tier == context["tier"], "proof-tier")
    require(review["context_sha256"] == digest(context), "changed-context")
    items = [review[k] for k in ("candidate", "control", "recipe")] + review["evidence"]
    require(set(files) == {a["id"] for a in items}, "missing-evidence")
    for item in items:
        check_bytes(item, files[item["id"]])
    if not verdict_ref:
        return review
    verdict = resolve(verdict_ref)
    if not verdict or verdict.get("complete") is not True or verdict.get("decision") in (None, "abstain"):
        return review
    require(verdict.get("fingerprint") == digest(review), "stale-verdict")
    return validate(dict(review, decision=verdict["decision"], verdict_ref=verdict_ref), "review")
