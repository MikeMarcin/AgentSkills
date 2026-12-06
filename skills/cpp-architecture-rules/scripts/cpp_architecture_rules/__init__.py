"""A fail-closed checker for C++ and CMake architecture rules.

Keep this file free of syntax newer than the version it refuses: an older
interpreter must reach the refusal below and report it, not fail on a parse
error somewhere inside the package.
"""
import sys

MINIMUM_PYTHON = (3, 13)
ENGINE_VERSION = "0.1.0"


def python_refusal(version_info=None, executable=None):
    """Return the refusal message for an interpreter older than the floor, else None."""
    version_info = sys.version_info if version_info is None else version_info
    executable = sys.executable if executable is None else executable
    if tuple(version_info[:2]) >= MINIMUM_PYTHON:
        return None
    return (
        "cpp-architecture-rules requires Python {}.{} or newer; this is {}.{}.{} "
        "at {}.\n".format(
            MINIMUM_PYTHON[0],
            MINIMUM_PYTHON[1],
            version_info[0],
            version_info[1],
            version_info[2],
            executable,
        )
    )


_refusal = python_refusal()
if _refusal is not None:
    sys.stderr.write(_refusal)
    raise SystemExit(2)
