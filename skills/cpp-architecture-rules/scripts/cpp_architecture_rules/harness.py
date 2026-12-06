"""Test harness for a consumer's rule contract.

``run_check`` evaluates a rule set over an in-memory tree in the calling
process and returns the shape a subprocess would (``returncode``, ``stdout``,
``stderr``), so contract assertions written against the command line stand.
``Coverage`` collects which rule IDs fired across a contract and names every
registered rule that no case fired and no exemption explains.
``timing_sweep`` runs a pattern over growing hostile inputs and fails when one
exceeds its limit or time grows much faster than the input.
"""

from __future__ import annotations

import io
import re
import time
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass

from .cli import check
from .engine import Result, RuleSet
from .tree import MemoryTree


@dataclass(frozen=True)
class CheckResult:
    returncode: int
    stdout: str
    stderr: str
    result: Result


def run_check(
    ruleset: RuleSet | Callable[[], RuleSet],
    files: Mapping[str, bytes | str | OSError],
    *,
    prefilter: bool = True,
    coverage: "Coverage | None" = None,
) -> CheckResult:
    """Run ``ruleset`` over ``files`` (paths relative to the root) in process."""
    rules = ruleset() if callable(ruleset) else ruleset
    stdout = io.StringIO()
    stderr = io.StringIO()
    result = check(rules, MemoryTree(files, rules.scan_roots), prefilter=prefilter, stderr=stderr)
    if coverage is not None:
        coverage.record(result)
    return CheckResult(result.exit_code, stdout.getvalue(), stderr.getvalue(), result)


class Coverage:
    """Rule IDs fired across many runs, checked against a rule set."""

    def __init__(self) -> None:
        self.fired: set[str] = set()

    def record(self, result: Result) -> None:
        self.fired |= result.fired

    def uncovered(self, ruleset: RuleSet, exemptions: Mapping[str, str]) -> list[str]:
        """Registered rules neither fired nor exempted with a nonempty reason,
        plus exemptions naming rules that do not exist."""
        problems: list[str] = []
        ids = [rule.id for rule in ruleset.rules]
        for rule_id in ids:
            reason = exemptions.get(rule_id, "")
            if rule_id not in self.fired and not reason.strip():
                problems.append(f"rule {rule_id} is fired by no contract case and has no exemption")
        for rule_id in sorted(set(exemptions) - set(ids)):
            problems.append(f"exemption names unknown rule {rule_id}")
        return problems


@dataclass(frozen=True)
class SweepPoint:
    size: int
    seconds: float


def timing_sweep(
    pattern: re.Pattern[str] | str,
    make_input: Callable[[int], str],
    *,
    sizes: Iterable[int] = (20_000, 80_000, 320_000),
    limit_seconds: float = 1.0,
    slack: float = 2.5,
) -> list[SweepPoint]:
    """Time ``pattern.search`` over inputs of growing size.

    Raises AssertionError when one input takes longer than ``limit_seconds``,
    or when time grows by more than ``slack`` times the size ratio between
    consecutive inputs (a quadratic pattern grows by the ratio squared).
    Times under five milliseconds are too noisy to compare and pass.
    """
    compiled = re.compile(pattern) if isinstance(pattern, str) else pattern
    points: list[SweepPoint] = []
    for size in sizes:
        text = make_input(size)
        started = time.perf_counter()
        compiled.search(text)
        elapsed = time.perf_counter() - started
        if elapsed > limit_seconds:
            raise AssertionError(f"pattern {compiled.pattern!r} took {elapsed:.3f}s on {size} characters")
        points.append(SweepPoint(size, elapsed))
    floor = 0.005
    for previous, current in zip(points, points[1:]):
        allowed = max(previous.seconds, floor) * (current.size / previous.size) * slack
        if current.seconds > floor and current.seconds > allowed:
            raise AssertionError(
                f"pattern {compiled.pattern!r} grew from {previous.seconds:.4f}s at {previous.size} "
                f"to {current.seconds:.4f}s at {current.size} characters"
            )
    return points
