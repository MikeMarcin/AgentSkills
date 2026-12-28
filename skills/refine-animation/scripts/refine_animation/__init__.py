"""Local, explicit animation consumer context. Shared by both packages."""
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re

VERSION = "animation-exchange/1.0"
SCHEMA_SHA256 = "fbdd893767527070665871577b9ea25e6fbaee13bb045e59186e5780e4be92d8"
PACKAGE = Path(__file__).resolve().parents[2]
SKILL = __package__.replace("_", "-")


class Refusal(ValueError):
    """Only fixed, safe diagnostics may cross the consumer boundary.

    Raise it after the except block. "from None" hides the original error, which can
    hold a file name or input, but keeps it in __context__.
    """


def require(condition, reason):
    if not condition:
        raise Refusal(reason)


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value):
    return sha256(value if isinstance(value, bytes) else encode(value)).hexdigest()


def decode(raw):
    def unique(pairs):
        require(len(dict(pairs)) == len(pairs), "duplicate-key")
        return dict(pairs)

    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
        encode(value)  # Reject even overflowed exponents and non-finite constants.
        return value
    except Refusal:
        raise
    except (ValueError, RecursionError):
        pass
    raise Refusal("invalid-json")


@dataclass(frozen=True)
class Profile:
    project: str
    audience: str
    principal: str
    adapter: str
    scratch: Path
    fingerprint: str


def profile(root):
    root = Path(root)
    require(root.is_absolute(), "absolute-root-required")
    root = root.resolve()
    path = root / ".mask" / "skill-config" / SKILL / "project.json"
    raw = None
    try:
        require(path.resolve() == path and path.is_file(), "missing-context")
        raw = path.read_bytes()
    except OSError:
        pass
    require(raw is not None, "missing-context")
    data = decode(raw)
    keys = {"project", "principal", "audience", "revision", "scratch", "adapter"}
    require(isinstance(data, dict) and data.keys() == keys | {"contract", "schema_sha256"}
            and all(isinstance(data[k], str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", data[k])
                    for k in keys), "invalid-context")
    require(data["contract"] == VERSION, "contract-version")
    require(data["schema_sha256"] == SCHEMA_SHA256, "schema-digest")
    scratch = root / data["scratch"]
    require(scratch.is_dir() and not scratch.is_symlink(), "invalid-scratch")
    return Profile(data["project"], data["audience"], data["principal"], data["adapter"],
                   scratch, digest(data))
