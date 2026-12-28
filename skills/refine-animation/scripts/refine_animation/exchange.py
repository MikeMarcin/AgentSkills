"""Closed animation-exchange/1.0 records. This module never resolves artifact IDs."""
from datetime import datetime

from jsonschema import Draft202012Validator, FormatChecker
from rfc3339_validator import validate_rfc3339

from . import PACKAGE, SCHEMA_SHA256, VERSION, Refusal, decode, digest, encode, require


def schema():
    data = (PACKAGE / "references/schema.json").read_bytes()
    require(digest(data) == SCHEMA_SHA256, "schema-digest")
    return decode(data)


SCHEMA = schema()
FORMATS = FormatChecker()


def validator(definition):
    return Draft202012Validator({"$defs": SCHEMA["$defs"], **definition}, format_checker=FORMATS)


RECORDS = {kind: validator({"$ref": "#/$defs/" + kind})
           for kind in ("query", "results", "checkout", "review")}
GRANT = validator({"$ref": "#/$defs/grant"})


def timestamp(value):
    require(isinstance(value, str) and validate_rfc3339(value.upper()), "invalid-time")
    return datetime.fromisoformat(value.upper())


def artifact(identifier, revision, raw):
    return dict(id=identifier, revision=revision, sha256=digest(raw), bytes=len(raw))


def check_bytes(item, raw):
    require(isinstance(raw, bytes) and len(raw) == item["bytes"] and digest(raw) == item["sha256"],
            "artifact-mismatch")


def matches(query, take):
    return (all(query[key] == take[key] for key in ("rig", "strike", "support"))
            and query["root"] in ("any", take["root"])
            and bool(set(query["terms"]).intersection(take["tags"])))


def validate(record, kind=None):
    """Validate structure and internal invariants, without granting permission."""
    require(isinstance(record, dict) and record.get("contract") == VERSION, "contract-version")
    actual = record.get("kind")
    require(isinstance(actual, str) and actual in RECORDS and kind in (None, actual), "record-kind")
    encodable = False
    try:
        encode(record)
        encodable = True
    except (ValueError, TypeError, RecursionError):
        pass
    require(encodable, "invalid-json")
    error = next(RECORDS[actual].iter_errors(record), None)
    if error:
        path = set(error.path)
        if "timebase" in path:
            raise Refusal("invalid-rate")
        if error.validator == "format":
            raise Refusal("invalid-time")
        raise Refusal("invalid-" + actual)

    artifacts = []
    if actual == "results":
        for hit in record["hits"]:
            if "preview" in hit:
                artifacts.append(hit["preview"])
        takes = [hit["take"] for hit in record["hits"]]
        require(len({(t["take_id"], t["revision"]) for t in takes}) == len(takes), "ambiguous-selector")
    elif actual == "checkout":
        takes = [record["take"]]
        source = record["take"]["source"]
        grants = record["grants"]
        require(len({g["use"] for g in grants}) == len(grants), "conflicting-grant")
        require(len({(g["project"], g["audience"], g["policy_revision"]) for g in grants}) == 1
                and all(g["artifact_sha256"] == source["sha256"] for g in grants), "grant-scope")
        if record["state"] == "pending":
            require(record["staged"] == source, "proxy-substitution")
    else:
        takes = []
        if actual == "review":
            artifacts.extend(record[k] for k in ("candidate", "control", "recipe"))
            artifacts.extend(record["evidence"])
            require(len({(a["id"], a["revision"]) for a in artifacts}) == len(artifacts),
                    "duplicate-artifact")

    for take in takes:
        artifacts.append(take["source"])
        first, end = take["first"], take["end_exclusive"]
        require(first < end and all(first <= mark["sample"] < end for mark in take["landmarks"]),
                "invalid-range")
    identities = {}
    for item in artifacts:
        require(identities.setdefault((item["id"], item["revision"]), item) == item, "changed-artifact")
    return record


def bind(query, results, checkout=None):
    validate(query, "query")
    validate(results, "results")
    require(query["request_id"] == results["request_id"], "request-mismatch")
    require(len(results["hits"]) <= query["limit"], "result-limit")
    require(all(matches(query, hit["take"]) and hit["availability"] != "restricted"
                for hit in results["hits"]), "ineligible-hit")
    if checkout is None:
        return
    validate(checkout, "checkout")
    require(checkout["request_id"] == query["request_id"], "request-mismatch")
    require(checkout["snapshot"] == results["snapshot"], "stale-snapshot")
    require(any(h["take"] == checkout["take"]
                and (checkout["state"] == "blocked" or h["availability"] in ("online", "cached"))
                for h in results["hits"]), "selection-mismatch")
    require(all(g["project"] == query["project"] and g["audience"] == query["audience"]
                for g in checkout["grants"]), "grant-scope")
    if checkout["state"] == "pending":
        require(set(query["uses"]) <= {g["use"] for g in checkout["grants"]}, "missing-grant")
