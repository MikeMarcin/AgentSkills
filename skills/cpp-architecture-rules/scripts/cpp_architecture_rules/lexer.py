"""Split C++ text into code, comments and literals by plain search.

The lexer holds no regular expression and no recursion. Every terminator is
found with ``str.find`` from a position that only moves forward, and a cached
search result is reused until the scan passes it, so the work is linear in the
input whatever its shape: a 400,000-character comment, a one-line literal of a
megabyte or an unterminated comment all cost one pass.

It follows translation phases 2 and 3 closely enough for boundary rules:
a backslash before a newline continues a ``//`` comment or a quoted literal,
an unterminated ``/*`` comment runs to the end of the input, an unterminated
quoted literal ends at the end of its line, raw strings end only at their own
``)delimiter"``, and a ``'`` inside a number is a digit separator. Trigraphs,
universal character names and the preprocessor are not modelled.
"""

from __future__ import annotations

from dataclasses import dataclass

CODE = "code"
LINE_COMMENT = "line_comment"
BLOCK_COMMENT = "block_comment"
STRING = "string"
CHAR = "char"
RAW_STRING = "raw_string"

COMMENTS = frozenset((LINE_COMMENT, BLOCK_COMMENT))
LITERALS = frozenset((STRING, CHAR, RAW_STRING))

_STRING_PREFIXES = ("u8", "u", "U", "L")
_RAW_PREFIXES = ("u8R", "uR", "UR", "LR", "R")
_RAW_DELIMITER_LIMIT = 16
_RAW_DELIMITER_FORBIDDEN = frozenset((" ", "(", ")", "\\", "\t", "\v", "\f", "\n"))


@dataclass(frozen=True, slots=True)
class Segment:
    """One lexical region: ``text[start:end]`` of ``kind``.

    ``terminated`` is False for a comment or literal that reached the end of
    its line (quoted literal) or of the input (block comment, raw string)
    without its terminator.
    """

    kind: str
    start: int
    end: int
    terminated: bool = True


def _is_identifier_char(character: str) -> bool:
    return character.isalnum() or character == "_"


class _Finder:
    """``str.find`` with each needle's last answer remembered.

    An answer found from position ``p`` stays true for any later query at or
    after ``p`` and not past the answer, including "not found". The lexer's
    positions only move forward, so each needle's scan covers the input
    about once, however many literals or escapes the input holds.
    """

    __slots__ = ("text", "_cache")

    def __init__(self, text: str):
        self.text = text
        self._cache: dict[str, tuple[int, int]] = {}

    def next(self, needle: str, position: int, limit: int | None = None) -> int:
        """First ``needle`` at or after ``position`` (and before ``limit``), or -1."""
        cached = self._cache.get(needle)
        if cached is not None and cached[0] <= position and (cached[1] == -1 or cached[1] >= position):
            found = cached[1]
        else:
            found = self.text.find(needle, position)
            self._cache[needle] = (position, found)
        if limit is not None and found >= limit:
            return -1
        return found


def _line_comment_end(finder: _Finder, position: int) -> int:
    """End of a ``//`` comment body starting at ``position``; spliced lines continue it."""
    text = finder.text
    end = finder.next("\n", position)
    while end > 0 and text[end - 1] == "\\":
        end = finder.next("\n", end + 1)
    return len(text) if end == -1 else end


def _quoted_end(finder: _Finder, position: int, quote: str) -> tuple[int, bool]:
    """End of a quoted literal whose body starts at ``position``.

    Returns the index after the closing quote and True, or the end of the
    line (the newline is not part of the literal) and False when the line
    ends first. A backslash escapes the next character; a backslash before
    the newline splices the next line on.
    """
    length = len(finder.text)
    while True:
        line_end = finder.next("\n", position)
        if line_end == -1:
            line_end = length
        closing = finder.next(quote, position, line_end)
        escape = finder.next("\\", position, line_end)
        if escape != -1 and (closing == -1 or escape < closing):
            if escape + 1 == line_end and line_end < length:
                position = line_end + 1  # line splice: continue on the next line
            else:
                position = min(escape + 2, line_end)
            continue
        if closing != -1:
            return closing + 1, True
        return line_end, False


def _literal_prefix(text: str, quote_position: int, floor: int, prefixes: tuple[str, ...]) -> str:
    """The encoding or raw prefix written directly before a quote, if any."""
    for prefix in prefixes:
        start = quote_position - len(prefix)
        if start < floor or text[start:quote_position] != prefix:
            continue
        if start > 0 and _is_identifier_char(text[start - 1]):
            continue
        return prefix
    return ""


def lex(text: str) -> tuple[Segment, ...]:
    """Return the segments of ``text`` in order; together they cover it exactly."""
    segments: list[Segment] = []
    length = len(text)
    code_start = 0
    position = 0
    finder = _Finder(text)
    # The most recent ``'`` inside code and the start of the token holding
    # it, so a long run of digit separators is scanned back only once.
    previous_quote = -1
    previous_token_start = -1

    def emit(kind: str, start: int, end: int, terminated: bool = True) -> None:
        if start < end:
            segments.append(Segment(kind, start, end, terminated))

    def token_start(before: int) -> int:
        index = before
        while index >= code_start:
            if index == previous_quote:
                return previous_token_start
            character = text[index]
            if not (_is_identifier_char(character) or character in ".'"):
                break
            index -= 1
        return index + 1

    while position < length:
        nearest = -1
        for needle in ("/", '"', "'"):
            found = finder.next(needle, position)
            if found != -1 and (nearest == -1 or found < nearest):
                nearest = found
        if nearest == -1:
            break
        character = text[nearest]
        if character == "/":
            following = text[nearest + 1 : nearest + 2]
            if following == "/":
                end = _line_comment_end(finder, nearest + 2)
                emit(CODE, code_start, nearest)
                emit(LINE_COMMENT, nearest, end)
                code_start = position = end
            elif following == "*":
                close = finder.next("*/", nearest + 2)
                end = length if close == -1 else close + 2
                emit(CODE, code_start, nearest)
                emit(BLOCK_COMMENT, nearest, end, close != -1)
                code_start = position = end
            else:
                position = nearest + 1
            continue
        if character == "'":
            start = token_start(nearest - 1)
            if start < nearest:
                first = text[start]
                is_number = first.isdigit() or (
                    first == "." and start + 1 < nearest and text[start + 1].isdigit()
                )
                if is_number:
                    previous_quote = nearest
                    previous_token_start = start
                    position = nearest + 1
                    continue
            prefix = _literal_prefix(text, nearest, code_start, _STRING_PREFIXES)
            end, terminated = _quoted_end(finder, nearest + 1, "'")
            emit(CODE, code_start, nearest - len(prefix))
            emit(CHAR, nearest - len(prefix), end, terminated)
            code_start = position = end
            continue
        # A double quote: a raw string or an ordinary string literal.
        raw_prefix = _literal_prefix(text, nearest, code_start, _RAW_PREFIXES)
        if raw_prefix:
            open_paren = text.find("(", nearest + 1, nearest + 2 + _RAW_DELIMITER_LIMIT)
            delimiter = text[nearest + 1 : open_paren] if open_paren != -1 else None
            if delimiter is not None and not any(c in _RAW_DELIMITER_FORBIDDEN for c in delimiter):
                closing = ")" + delimiter + '"'
                close = text.find(closing, open_paren + 1)  # once per raw string; it ends there
                end = length if close == -1 else close + len(closing)
                emit(CODE, code_start, nearest - len(raw_prefix))
                emit(RAW_STRING, nearest - len(raw_prefix), end, close != -1)
                code_start = position = end
                continue
        prefix = _literal_prefix(text, nearest, code_start, _STRING_PREFIXES)
        end, terminated = _quoted_end(finder, nearest + 1, '"')
        emit(CODE, code_start, nearest - len(prefix))
        emit(STRING, nearest - len(prefix), end, terminated)
        code_start = position = end
    emit(CODE, code_start, length)
    return tuple(segments)


def _blank(text: str, segment: Segment, replacement: str) -> str:
    """Replace a segment, keeping its newlines so line numbers survive."""
    newlines = text.count("\n", segment.start, segment.end)
    return replacement + "\n" * newlines


def strip(text: str, segments: tuple[Segment, ...], *, literals: bool) -> str:
    """Text with comments replaced by one space; literals emptied when asked.

    An emptied literal keeps its quotes (``""`` or ``''``) so the code around
    it still reads as an expression. Newlines inside a removed region are kept.
    """
    parts: list[str] = []
    for segment in segments:
        if segment.kind in COMMENTS:
            parts.append(_blank(text, segment, " "))
        elif literals and segment.kind in (STRING, RAW_STRING):
            parts.append(_blank(text, segment, '""'))
        elif literals and segment.kind == CHAR:
            parts.append(_blank(text, segment, "''"))
        else:
            parts.append(text[segment.start : segment.end])
    return "".join(parts)


_WHITESPACE = " \t\n\r\f\v"
_TO_SPACE = str.maketrans({character: " " for character in _WHITESPACE})


def compact(text: str) -> str:
    """Every run of ASCII whitespace becomes one space."""
    text = text.translate(_TO_SPACE)
    while "  " in text:
        text = text.replace("    ", " ").replace("  ", " ")
    return text
