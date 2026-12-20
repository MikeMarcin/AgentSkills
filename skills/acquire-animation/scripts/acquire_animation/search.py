"""Search bounded metadata. No reader for original bytes participates here."""
from datetime import datetime, timezone
from pathlib import Path

from . import VERSION, Refusal, decode, digest, encode, require
from .exchange import bind, matches, validate

MAX_LISTING = 4 * 1024 * 1024


def listing(path):
    """Return a local, bounded metadata provider for an operator-selected file."""
    def read(profile, query):
        try:
            with Path(path).open("rb") as stream:
                data = stream.read(MAX_LISTING + 1)
        except FileNotFoundError:
            raise Refusal("missing-catalog") from None
        require(len(data) <= MAX_LISTING, "catalog-limit")
        return decode(data)
    return read


def search(profile, query, providers, visible):
    """Return the wire results plus immutable local selection fingerprints."""
    validate(query, "query")
    require((query["project"], query["audience"]) == (profile.project, profile.audience), "scope-mismatch")
    require("list" in query["uses"], "list-required")
    provider = providers.get(profile.adapter)
    result = dict(contract=VERSION, kind="results", request_id=query["request_id"],
                  coverage="unavailable", snapshot="unavailable", hits=[], diagnostics=[],
                  as_of=datetime.now(timezone.utc).isoformat())
    try:
        require(provider is not None, "missing-provider")
        catalog = provider(profile, decode(encode(query)))
    except (OSError, Refusal) as error:
        reason = str(error) if isinstance(error, Refusal) else ""
        result["diagnostics"] = [reason if reason in ("missing-provider", "missing-catalog")
                                 else "unavailable-catalog"]
    else:
        require(isinstance(catalog, dict) and set(catalog) == {"snapshot", "coverage", "as_of", "hits"},
                "catalog-shape")
        require(len(encode(catalog)) <= MAX_LISTING, "catalog-limit")
        validate({**result, **catalog}, "results")
        result.update({k: catalog[k] for k in ("snapshot", "coverage", "as_of")})
        ranked = []
        for item in catalog["hits"]:
            take = item["take"]
            if item["availability"] == "restricted" or not matches(query, take):
                continue
            if visible(profile, take, take["source"], "list") is not True:
                continue
            score = len(set(query["terms"]).intersection(take["tags"]))
            hit = dict(take=take, availability=item["availability"],
                       basis=f"{score} matching tags and exact rig and limb roles")
            if ("view" in query["uses"] and "preview" in item
                    and visible(profile, take, item["preview"], "view") is True):
                hit["preview"] = item["preview"]
            ranked.append((-score, take["take_id"], take["revision"], hit))
        result["hits"] = [item[-1] for item in sorted(ranked)[:query["limit"]]]
        if result["coverage"] != "complete":
            result["diagnostics"] = [result["coverage"] + "-catalog"]
        elif not ranked:
            result["diagnostics"] = ["no-eligible-performance"]
    bind(query, result)
    return result, dict(profile=profile.fingerprint, query=digest(query), results=digest(result))
