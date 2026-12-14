"""Declared rule kinds.

Each rule has a stable ``id``, says which files it reads (``scope`` globs
below a scan root, or one named ``path``), which view of their text it reads,
and the message it reports. A pattern is a compiled ``re.Pattern``, a regular
expression string, or a :class:`Lit` for a plain substring. ``requires`` names
literals that must all appear in a file's view before the pattern runs; a
:class:`Lit` pattern requires itself.

Messages are ``str.format`` templates. Every rule offers ``{path}``; the
other fields each kind offers are listed on the kind. A callable taking the
same fields as keyword arguments may replace a template.

A rule that fits none of these is a :class:`Procedure`: a named function
with an ID that yields its messages.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from . import cmake_text
from .tree import RAW, SourceFile

if TYPE_CHECKING:
    from .engine import Context


@dataclass(frozen=True, slots=True)
class Lit:
    """A plain substring pattern: no regular-expression meaning at all."""

    text: str

    def search(self, haystack: str) -> "_LiteralMatch | None":
        index = haystack.find(self.text)
        return None if index == -1 else _LiteralMatch(self.text, index)

    def count(self, haystack: str) -> int:
        return haystack.count(self.text) if self.text else 0


@dataclass(frozen=True, slots=True)
class _LiteralMatch:
    text: str
    index: int

    def group(self, number: int = 0) -> str:
        if number != 0:
            raise IndexError(number)
        return self.text

    def start(self) -> int:
        return self.index


Pattern = re.Pattern[str] | Lit
PatternSpec = re.Pattern[str] | Lit | str
Message = str | Callable[..., str]


def compile_pattern(spec: PatternSpec) -> Pattern:
    if isinstance(spec, Lit):
        return spec
    if isinstance(spec, re.Pattern):
        return spec
    if isinstance(spec, str):
        return re.compile(spec)
    raise TypeError(f"a pattern is a regular expression, a compiled pattern or a Lit: {spec!r}")


def count_matches(pattern: Pattern, text: str) -> int:
    if isinstance(pattern, Lit):
        return pattern.count(text)
    return sum(1 for _ in pattern.finditer(text))


def render(message: Message, **fields: Any) -> str:
    if callable(message):
        return message(**fields)
    return message.format_map(fields)


def _as_tuple(value: str | Iterable[str] | None) -> tuple[str, ...]:
    if value is None:
        return ()
    if isinstance(value, str):
        return (value,)
    return tuple(value)


@dataclass(kw_only=True)
class Rule:
    """Fields every kind shares.

    ``scope``: globs (``PurePosixPath.full_match`` syntax, ``**`` crosses
    directories) that must each start inside a scan root, or ``path``: one
    named file. ``require_files``: an empty scope is a failure, not a pass.
    ``needs``: files without which the rule cannot be judged; when one is
    missing the engine reports it once and skips the rule.
    """

    id: str
    message: Message
    scope: tuple[str, ...] = ()
    path: str | None = None
    exclude: tuple[str, ...] = ()
    view: str = RAW
    requires: tuple[str, ...] = ()
    require_files: bool = True
    needs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        self.scope = _as_tuple(self.scope)
        self.exclude = _as_tuple(self.exclude)
        self.requires = _as_tuple(self.requires)
        self.needs = _as_tuple(self.needs)
        if not self.id or any(character.isspace() for character in self.id):
            raise ValueError(f"rule ID must be nonempty without spaces: {self.id!r}")
        if self.scope and self.path:
            raise ValueError(f"rule {self.id}: give scope or path, not both")
        if not self.scope and not self.path and not self.may_name_no_files():
            raise ValueError(f"rule {self.id}: give exactly one of scope or path")
        if self.path is not None and self.path not in self.needs and self.needs_own_path():
            self.needs = (*self.needs, self.path)

    def needs_own_path(self) -> bool:
        return True

    def may_name_no_files(self) -> bool:
        return False

    def prefilter_literals(self) -> tuple[str, ...]:
        return self.requires

    def evaluate(self, context: "Context") -> Iterator[str]:
        raise NotImplementedError


@dataclass(kw_only=True)
class _PatternRule(Rule):
    pattern: PatternSpec

    def __post_init__(self) -> None:
        super().__post_init__()
        self.pattern = compile_pattern(self.pattern)
        if isinstance(self.pattern, Lit) and self.pattern.text not in self.requires:
            self._prefilter = (*self.requires, self.pattern.text)
        else:
            self._prefilter = self.requires

    def prefilter_literals(self) -> tuple[str, ...]:
        return self._prefilter


@dataclass(kw_only=True)
class Forbid(_PatternRule):
    """Fail each file in scope (minus ``allow``) whose view matches.

    Message fields: ``path``, ``match``, ``pattern``.
    """

    allow: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        super().__post_init__()
        self.allow = _as_tuple(self.allow)

    def evaluate(self, context: "Context") -> Iterator[str]:
        allowed = frozenset(self.allow)
        extra = self.message_fields()
        for source in context.files(self):
            if source.path in allowed:
                continue
            text = context.text(self, source)
            if text is None:
                continue
            found = self.pattern.search(text)
            if found is not None:
                yield render(
                    self.message,
                    path=source.path,
                    match=found.group(0),
                    pattern=_pattern_text(self.pattern),
                    **extra,
                )

    def message_fields(self) -> dict[str, str]:
        return {}


@dataclass(kw_only=True)
class EffectOwner(Forbid):
    """Only the ``owners`` may use an effect: any other file in scope whose
    view matches fails. Message fields: ``path``, ``match``, ``pattern``,
    ``effect``, ``owners`` (the owners joined by ``owner_separator``)."""

    effect: str
    owners: tuple[str, ...]
    owner_separator: str = ", "

    def __post_init__(self) -> None:
        self.owners = _as_tuple(self.owners)
        self.allow = self.owners
        super().__post_init__()

    def message_fields(self) -> dict[str, str]:
        return {"effect": self.effect, "owners": self.owner_separator.join(self.owners)}


@dataclass(kw_only=True)
class Require(_PatternRule):
    """Fail each file in scope (or the named file) whose view does not match.

    Message fields: ``path``, ``pattern``.
    """

    def prefilter_literals(self) -> tuple[str, ...]:
        # A missing literal is itself the violation; never skip the pattern.
        return ()

    def evaluate(self, context: "Context") -> Iterator[str]:
        for source in context.files(self):
            text = context.text(self, source)
            if text is None:
                continue
            if self.pattern.search(text) is None:
                yield render(self.message, path=source.path, pattern=_pattern_text(self.pattern))


@dataclass(kw_only=True)
class Count(_PatternRule):
    """Fail each file whose count of non-overlapping matches is not ``expected``
    (an int, or an inclusive ``(low, high)`` pair). Message fields: ``path``,
    ``count``, ``expected``, ``pattern``."""

    expected: int | tuple[int, int]

    def prefilter_literals(self) -> tuple[str, ...]:
        low = self.expected[0] if isinstance(self.expected, tuple) else self.expected
        return super().prefilter_literals() if low == 0 else ()

    def evaluate(self, context: "Context") -> Iterator[str]:
        low, high = self.expected if isinstance(self.expected, tuple) else (self.expected, self.expected)
        for source in context.files(self):
            text = context.text(self, source)
            number = 0 if text is None else count_matches(self.pattern, text)
            if not low <= number <= high:
                yield render(
                    self.message,
                    path=source.path,
                    count=number,
                    expected=self.expected,
                    pattern=_pattern_text(self.pattern),
                )


@dataclass(kw_only=True)
class Exists(Rule):
    """Fail when the named file is missing (``present=True``) or present
    (``present=False``). Message fields: ``path``."""

    present: bool = True
    require_files: bool = False

    def needs_own_path(self) -> bool:
        return False

    def evaluate(self, context: "Context") -> Iterator[str]:
        assert self.path is not None
        if context.exists(self.path) != self.present:
            yield render(self.message, path=self.path)


@dataclass(kw_only=True)
class Sha256(Rule):
    """Fail when the named file's exact bytes do not hash to ``digest``.

    Message fields: ``path``, ``actual``, ``expected``.
    """

    digest: str

    def evaluate(self, context: "Context") -> Iterator[str]:
        for source in context.files(self):
            actual = source.sha256
            if actual != self.digest.lower():
                yield render(self.message, path=source.path, actual=actual, expected=self.digest.lower())


@dataclass(kw_only=True)
class OnlyFiles(_PatternRule):
    """The files in scope whose view matches must be exactly ``expected``.

    ``message`` reports a matching file not expected; ``missing_message``
    reports an expected file that does not match. Message fields: ``path``,
    ``pattern``, ``expected`` (sorted, joined by ", ").
    """

    expected: frozenset[str]
    missing_message: Message

    def __post_init__(self) -> None:
        super().__post_init__()
        self.expected = frozenset(self.expected)

    def evaluate(self, context: "Context") -> Iterator[str]:
        matched: set[str] = set()
        for source in context.files(self):
            text = context.text(self, source)
            if text is not None and self.pattern.search(text) is not None:
                matched.add(source.path)
        listed = ", ".join(sorted(self.expected))
        pattern = _pattern_text(self.pattern)
        for path in sorted(matched - self.expected):
            yield render(self.message, path=path, pattern=pattern, expected=listed)
        for path in sorted(self.expected - matched):
            yield render(self.missing_message, path=path, pattern=pattern, expected=listed)


@dataclass(kw_only=True)
class _CMakeRule(Rule):
    """Reads invocations of ``command`` (optionally with first argument
    ``target``) from a CMake file; ``pattern`` runs over each invocation's
    arguments joined by single spaces."""

    command: str
    target: str | None = None
    pattern: PatternSpec

    def __post_init__(self) -> None:
        super().__post_init__()
        self.pattern = compile_pattern(self.pattern)

    def _matches(self, context: "Context", source: SourceFile) -> tuple[int, list[str]]:
        if self.view == RAW:
            if source._cmake_commands is None:
                source._cmake_commands = tuple(cmake_text.commands(source.text))
            wanted = self.command.casefold()
            invocations = [
                cmd for cmd in source._cmake_commands
                if cmd.name == wanted and (self.target is None or (cmd.arguments and cmd.arguments[0] == self.target))
            ]
        else:
            text = context.text(self, source, prefilter=False)
            invocations = cmake_text.invocations(text or "", self.command, self.target)
        found = []
        for invocation in invocations:
            match = self.pattern.search(invocation.joined())
            if match is not None:
                found.append(match.group(0))
        return len(invocations), found


@dataclass(kw_only=True)
class CMakeRequire(_CMakeRule):
    """Fail unless some matching invocation's arguments match ``pattern``.

    Message fields: ``path``, ``command``, ``target``, ``pattern``,
    ``invocations`` (how many matching invocations were found).
    """

    def evaluate(self, context: "Context") -> Iterator[str]:
        for source in context.files(self):
            invocations, found = self._matches(context, source)
            if not found:
                yield render(
                    self.message,
                    path=source.path,
                    command=self.command,
                    target=self.target or "",
                    pattern=_pattern_text(self.pattern),
                    invocations=invocations,
                )


@dataclass(kw_only=True)
class CMakeForbid(_CMakeRule):
    """Fail when any matching invocation's arguments match ``pattern``.

    Message fields: ``path``, ``command``, ``target``, ``pattern``, ``match``.
    """

    def evaluate(self, context: "Context") -> Iterator[str]:
        for source in context.files(self):
            _, found = self._matches(context, source)
            if found:
                yield render(
                    self.message,
                    path=source.path,
                    command=self.command,
                    target=self.target or "",
                    pattern=_pattern_text(self.pattern),
                    match=found[0],
                )


@dataclass(kw_only=True)
class Procedure(Rule):
    """A named function for a rule no declared kind expresses.

    ``function(context, rule)`` yields messages. It reads files through
    ``context`` so each is still read once and failures stay closed. Without
    ``scope`` or ``path`` it reads only what it names itself.
    """

    function: Callable[["Context", "Procedure"], Iterable[str]]
    message: Message = ""
    require_files: bool = False

    def may_name_no_files(self) -> bool:
        return True

    def evaluate(self, context: "Context") -> Iterator[str]:
        yield from self.function(context, self)


def _pattern_text(pattern: Pattern) -> str:
    return pattern.text if isinstance(pattern, Lit) else pattern.pattern


RULE_KINDS: Mapping[str, type[Rule]] = {
    kind.__name__: kind
    for kind in (EffectOwner, Forbid, Require, Count, Exists, Sha256, OnlyFiles, CMakeRequire, CMakeForbid, Procedure)
}
