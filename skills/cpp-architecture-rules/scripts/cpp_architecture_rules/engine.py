"""Run a rule set over a tree: every rule, each file read once, fail closed.

Outcomes:

* exit 0: every registered rule was evaluated and none reported anything;
* exit 1: violations were reported (each is said when found, then the count);
* exit 2: the check could not be completed, so its silence proves nothing:
  an unreadable file, an exception inside a rule, an empty scope that must
  have files, or fewer rules evaluated than registered. Violations found on
  the way are still reported.

A missing file a rule ``needs`` is a violation, reported once per file; the
rules that need it are skipped and still count as evaluated.
"""

from __future__ import annotations

import re
import time
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, field
from glob import translate
from pathlib import PurePosixPath

from .rules import Rule
from .tree import STANDARD_VIEWS, SourceFile, Tree, is_glob, normalize_scan_root

MISSING_FILE_MESSAGE = "required file is missing: {path}"


def _glob_path(path: str) -> str:
    normalized = PurePosixPath(path).as_posix()
    return "" if normalized == "." else normalized


from functools import lru_cache


@lru_cache(maxsize=None)
def _compile_glob(pattern: str) -> re.Pattern[str]:
    # PurePosixPath.full_match uses this translation on normalized paths.
    return re.compile(translate(_glob_path(pattern), recursive=True, include_hidden=True, seps="/"))


class RuleSetError(ValueError):
    """A rule set that cannot be registered as declared."""


class RuleSet:
    """Ordered rules over declared scan roots, with optional extra views.

    ``missing_message`` formats the D2 violation for a needed file that is
    missing; ``format_violation`` and ``format_summary`` shape the report.
    """

    def __init__(
        self,
        name: str,
        scan_roots: Iterable[str],
        *,
        missing_message: str = MISSING_FILE_MESSAGE,
    ):
        self.name = name
        self.scan_roots = tuple(normalize_scan_root(root) for root in scan_roots)
        if not self.scan_roots:
            raise RuleSetError(f"rule set {name}: declare at least one scan root")
        self.missing_message = missing_message
        self.rules: list[Rule] = []
        self.views: dict[str, Callable[[SourceFile], str]] = {}
        self._ids: set[str] = set()

    def add(self, rule: Rule) -> Rule:
        if rule.id in self._ids:
            raise RuleSetError(f"rule set {self.name}: duplicate rule ID {rule.id}")
        for pattern in (*rule.scope, *rule.exclude):
            self._check_scope(rule, pattern)
        if rule.view not in STANDARD_VIEWS and rule.view not in self.views:
            raise RuleSetError(f"rule {rule.id}: unknown view {rule.view!r}")
        self._ids.add(rule.id)
        self.rules.append(rule)
        return rule

    def extend(self, rules: Iterable[Rule]) -> None:
        for rule in rules:
            self.add(rule)

    def view(self, name: str) -> Callable[[Callable[[SourceFile], str]], Callable[[SourceFile], str]]:
        """Decorator registering an extra view built from a source file."""
        if name in STANDARD_VIEWS or name in self.views:
            raise RuleSetError(f"rule set {self.name}: view {name!r} already exists")

        def register(builder: Callable[[SourceFile], str]) -> Callable[[SourceFile], str]:
            self.views[name] = builder
            return builder

        return register

    def _check_scope(self, rule: Rule, pattern: str) -> None:
        path = PurePosixPath(pattern)
        if path.is_absolute() or ".." in path.parts or "\\" in pattern:
            raise RuleSetError(f"rule {rule.id}: scope must be a relative POSIX glob: {pattern!r}")
        if not is_glob(pattern):
            return
        inside = any(pattern.startswith(root + "/") and not is_glob(root) for root in self.scan_roots)
        if not inside:
            raise RuleSetError(
                f"rule {rule.id}: scope {pattern!r} must start inside a scan root "
                f"({', '.join(self.scan_roots)}); no scan starts at the repository root"
            )

    def format_violation(self, rule: Rule, message: str) -> str:
        return message

    def format_summary(self, violations: int) -> str:
        noun = "violation" if violations == 1 else "violations"
        return f"{self.name}: {violations} {noun}"

    def format_failure(self, failure: str) -> str:
        return f"{self.name}: check incomplete: {failure}"


@dataclass(slots=True)
class Violation:
    rule: str
    message: str


@dataclass
class Result:
    """What one run found. ``fired`` holds every rule ID that reported."""

    violations: list[Violation] = field(default_factory=list)
    failures: list[str] = field(default_factory=list)
    fired: set[str] = field(default_factory=set)
    skipped: dict[str, tuple[str, ...]] = field(default_factory=dict)
    registered: int = 0
    evaluated: int = 0
    seconds: float = 0.0

    @property
    def exit_code(self) -> int:
        if self.failures:
            return 2
        return 1 if self.violations else 0


class Context:
    """What a rule reads through: file listing, single files and views.

    Each file is read once per run. A file that cannot be read is recorded
    as a failure once and left out of every rule that would read it.
    """

    def __init__(self, ruleset: RuleSet, tree: Tree, *, prefilter: bool):
        self.ruleset = ruleset
        self.tree = tree
        self.prefilter = prefilter
        self.failures: list[str] = []
        self._sources: dict[str, SourceFile | None] = {}
        self._listing: tuple[str, ...] | None = None
        self._glob_paths: tuple[tuple[str, str], ...] | None = None
        self._glob_path_map: dict[str, str] = {}
        self._scopes: dict[tuple[tuple[str, ...], tuple[str, ...]], tuple[str, ...]] = {}

    def listing(self) -> tuple[str, ...]:
        if self._listing is None:
            self._listing = self.tree.listing()
        return self._listing

    def exists(self, path: str) -> bool:
        return self.tree.exists(path)

    def source(self, path: str) -> SourceFile | None:
        """The file, read once; None (with a recorded failure) when unreadable,
        None without a failure when it does not exist."""
        if path in self._sources:
            return self._sources[path]
        source: SourceFile | None = None
        if self.tree.exists(path):
            try:
                source = SourceFile(path, self.tree.read(path), self.ruleset.views)
            except OSError as error:
                reason = error.strerror or type(error).__name__
                self.failures.append(f"cannot read {path}: {reason}")
        self._sources[path] = source
        return source

    def scope(self, patterns: tuple[str, ...], exclude: tuple[str, ...] = ()) -> tuple[str, ...]:
        """Paths the globs (or named paths) select, in sorted order."""
        key = (patterns, exclude)
        cached = self._scopes.get(key)
        if cached is not None:
            return cached
        selected: set[str] = set()
        globs = []
        for pattern in patterns:
            if is_glob(pattern):
                globs.append(pattern)
            elif self.tree.exists(pattern):
                selected.add(pattern)
        if globs:
            if self._glob_paths is None:
                self._glob_paths = tuple((path, _glob_path(path)) for path in self.listing())
                self._glob_path_map = dict(self._glob_paths)
            matchers = tuple(_compile_glob(pattern).match for pattern in globs)
            for path, normalized in self._glob_paths:
                if any(match(normalized) for match in matchers):
                    selected.add(path)
        if exclude and selected:
            exclusions = tuple(_compile_glob(pattern).match for pattern in exclude)
            for path in tuple(selected):
                normalized = self._glob_path_map.get(path)
                if normalized is None:
                    normalized = _glob_path(path)
                    self._glob_path_map[path] = normalized
                if any(match(normalized) for match in exclusions):
                    selected.remove(path)
        result = tuple(sorted(selected))
        self._scopes[key] = result
        return result

    def files(self, rule: Rule) -> Iterator[SourceFile]:
        """The readable files a rule's scope or path selects."""
        paths = (rule.path,) if rule.path is not None else self.scope(rule.scope, rule.exclude)
        if not paths and rule.require_files:
            where = rule.path if rule.path is not None else ", ".join(rule.scope)
            raise EmptyScope(f"rule {rule.id}: scope {where} matched no files")
        for path in paths:
            source = self.source(path)
            if source is not None:
                yield source

    def text(self, rule: Rule, source: SourceFile, *, prefilter: bool = True) -> str | None:
        """The rule's view of a file, or None when the prefilter shows the
        pattern cannot match (a required literal is absent)."""
        text = source.view(rule.view)
        if prefilter and self.prefilter:
            for literal in rule.prefilter_literals():
                if literal not in text:
                    return None
        return text

    def read_view(self, path: str, view: str) -> str | None:
        """For procedures: one named file's view, or None if missing or unreadable."""
        source = self.source(path)
        return None if source is None else source.view(view)


class EmptyScope(Exception):
    """A rule that must have files found none."""


def run(
    ruleset: RuleSet,
    tree: Tree,
    *,
    prefilter: bool = True,
    say: Callable[[str], None] | None = None,
) -> Result:
    """Evaluate every rule in registration order. ``say`` receives each
    violation line as it is found, then failures, then the summary."""
    started = time.perf_counter()
    result = Result(registered=len(ruleset.rules))
    context = Context(ruleset, tree, prefilter=prefilter)
    say = say or (lambda line: None)
    reported_missing: set[str] = set()
    failed_rules = 0

    for rule in list(ruleset.rules):
        missing = tuple(path for path in rule.needs if not tree.exists(path))
        if missing:
            for path in missing:
                if path not in reported_missing:
                    reported_missing.add(path)
                    message = ruleset.missing_message.format(path=path)
                    result.violations.append(Violation(rule.id, message))
                    say(ruleset.format_violation(rule, message))
            result.skipped[rule.id] = missing
            result.fired.add(rule.id)
            result.evaluated += 1
            continue
        try:
            for message in rule.evaluate(context):
                result.violations.append(Violation(rule.id, message))
                result.fired.add(rule.id)
                say(ruleset.format_violation(rule, message))
        except EmptyScope as empty:
            result.failures.append(str(empty))
            failed_rules += 1
            continue
        except Exception as error:  # noqa: BLE001: any rule error must fail the run
            result.failures.append(f"rule {rule.id} raised {type(error).__name__}: {error}")
            failed_rules += 1
            continue
        result.evaluated += 1

    result.failures[:0] = context.failures
    if result.evaluated + failed_rules != result.registered:
        result.failures.append(
            f"only {result.evaluated} of {result.registered} registered rules were evaluated"
        )
    for failure in result.failures:
        say(ruleset.format_failure(failure))
    say(ruleset.format_summary(len(result.violations)))
    result.seconds = time.perf_counter() - started
    return result
