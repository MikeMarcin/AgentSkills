"""Read CMake command invocations out of CMake text, by plain scanning.

``commands(text)`` returns each ``name(arguments)`` invocation with its
arguments split the way CMake splits them for unquoted, quoted and bracket
arguments. Comments (``# ...`` and ``#[[ ... ]]``) are skipped. Variable
references are not expanded and list arguments are not split on ``;``: rules
see the text the file holds. Nested parentheses inside an invocation are
counted, never recursed into.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Command:
    """One invocation. ``name`` is lower-cased; ``arguments`` keep their text
    (quoted arguments lose their quotes, escapes are left as written)."""

    name: str
    arguments: tuple[str, ...]
    start: int
    end: int

    @property
    def first(self) -> str:
        return self.arguments[0] if self.arguments else ""

    def joined(self) -> str:
        return " ".join(self.arguments)


def _bracket_open(text: str, position: int) -> int:
    """If ``text[position]`` opens ``[=*[``, return its ``=`` count, else -1."""
    if position >= len(text) or text[position] != "[":
        return -1
    index = position + 1
    while index < len(text) and text[index] == "=":
        index += 1
    if index < len(text) and text[index] == "[":
        return index - position - 1
    return -1


def _bracket_end(text: str, position: int, equals: int) -> tuple[int, int]:
    """Content start and end (after the closing bracket) of a bracket form at ``position``."""
    content_start = position + equals + 2
    closing = "]" + "=" * equals + "]"
    close = text.find(closing, content_start)
    if close == -1:
        return content_start, len(text)
    return content_start, close + len(closing)


def _skip_comment(text: str, position: int) -> int:
    """Index after the comment starting with ``#`` at ``position``."""
    equals = _bracket_open(text, position + 1)
    if equals >= 0:
        return _bracket_end(text, position + 1, equals)[1]
    end = text.find("\n", position)
    return len(text) if end == -1 else end


def _quoted_end(text: str, position: int) -> int:
    """Index after the closing quote of a quoted argument whose body starts at ``position``."""
    length = len(text)
    while position < length:
        quote = text.find('"', position)
        if quote == -1:
            return length
        backslashes = 0
        index = quote - 1
        while index >= position and text[index] == "\\":
            backslashes += 1
            index -= 1
        if backslashes % 2 == 0:
            return quote + 1
        position = quote + 1
    return length


def _identifier_start(character: str) -> bool:
    return character.isalpha() or character == "_"


def _identifier_char(character: str) -> bool:
    return character.isalnum() or character == "_"


def commands(text: str) -> tuple[Command, ...]:
    """Every command invocation in ``text``, in order."""
    found: list[Command] = []
    length = len(text)
    position = 0
    while position < length:
        character = text[position]
        if character == "#":
            position = _skip_comment(text, position)
            continue
        if character == '"':
            position = _quoted_end(text, position + 1)
            continue
        equals = _bracket_open(text, position)
        if equals >= 0:
            position = _bracket_end(text, position, equals)[1]
            continue
        if not _identifier_start(character) or (position > 0 and _identifier_char(text[position - 1])):
            position += 1
            continue
        name_end = position
        while name_end < length and _identifier_char(text[name_end]):
            name_end += 1
        open_paren = name_end
        while open_paren < length and text[open_paren] in " \t":
            open_paren += 1
        if open_paren >= length or text[open_paren] != "(":
            position = name_end
            continue
        arguments, end = _arguments(text, open_paren + 1)
        found.append(Command(text[position:name_end].lower(), tuple(arguments), position, end))
        position = end
    return tuple(found)


def _arguments(text: str, position: int) -> tuple[list[str], int]:
    """Arguments of an invocation whose ``(`` ends just before ``position``."""
    arguments: list[str] = []
    length = len(text)
    depth = 1
    current: list[str] = []

    def finish() -> None:
        if current:
            arguments.append("".join(current))
            current.clear()

    while position < length:
        character = text[position]
        if character == "#" and not current:
            position = _skip_comment(text, position)
            continue
        if character in " \t\r\n":
            finish()
            position += 1
            continue
        if character == '"' and not current:
            end = _quoted_end(text, position + 1)
            arguments.append(text[position + 1 : max(position + 1, end - 1)])
            position = end
            continue
        equals = _bracket_open(text, position) if not current else -1
        if equals >= 0:
            content_start, end = _bracket_end(text, position, equals)
            closing_length = equals + 2 if end <= length and text.endswith("]", 0, end) else 0
            arguments.append(text[content_start : end - closing_length])
            position = end
            continue
        if character == "(":
            depth += 1
        elif character == ")":
            depth -= 1
            if depth == 0:
                finish()
                return arguments, position + 1
        current.append(character)
        position += 1
    finish()
    return arguments, length


def invocations(text: str, name: str, target: str | None = None) -> tuple[Command, ...]:
    """Invocations of ``name`` (case-insensitive), optionally whose first argument is ``target``."""
    wanted = name.lower()
    return tuple(
        command
        for command in commands(text)
        if command.name == wanted and (target is None or command.first == target)
    )
