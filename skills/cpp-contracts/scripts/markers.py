"""Expose native clauses and retain their original source coordinates."""
from __future__ import annotations

import bisect
from collections import Counter
import json
import re
from dataclasses import dataclass
from pathlib import Path

from lexer import BLOCK_COMMENT, CODE, COMMENTS, LINE_COMMENT, lex


class Incomplete(Exception):
    """There is no reliable check result."""


@dataclass(frozen=True)
class Site:
    file: Path
    line: int
    column: int
    kind: str

    def __str__(self):
        return f"{self.file}:{self.line}:{self.column}"


PREFIX = re.compile(r"/[/*][ \t]*%")
FORMATTED = re.compile(r"(?:\s+\w+\s*\(|\s*(?:pre|post|contract_assert)\b)")
SPLIT_DELIMITER = re.compile(r"[/\*]\\[ \t]*\r?\n[/\*]")
KEYWORD = re.compile(r"\s*(pre|post|contract_assert)\s*\(")
LINE_MAP = re.compile(r'^# (\d+) ("(?:[^"\\]|\\.)*")', re.M)
LINE_START = re.compile(r"^# \d+ ", re.M)
TOKEN = re.compile(r"\b(pre|post|contract_assert)\s*\(")
MACRO = re.compile(r"^[ \t]*#[ \t]*define\s+(pre|post|contract_assert)\b", re.M)


def envelope(body, where):
    """Check only the outer native spelling. Leave all C++ semantics to GCC."""
    match = KEYWORD.match(body)
    if not match:
        raise Incomplete(f"{where}: expected pre(...), post(...) or contract_assert(...);")
    depth = 1
    for part in lex(body):
        if part.kind in COMMENTS or not part.terminated:
            raise Incomplete(f"{where}: nested comment or unfinished literal in marker")
        if part.kind != CODE:
            continue
        for i in range(max(match.end(), part.start), part.end):
            if body[i] == "(":
                depth += 1
            elif body[i] == ")":
                depth -= 1
                if depth == 0:
                    kind = match[1]
                    if not body[match.end():i].strip():
                        raise Incomplete(f"{where}: empty {kind} predicate")
                    suffix = ";" if kind == "contract_assert" else ""
                    if body[i + 1:].strip() != suffix:
                        raise Incomplete(f"{where}: expected {kind}(...){suffix}")
                    return kind
    return None  # caller must supply another marked line


class Locations:
    """Resolve columns in bytes and ignore line-map lookalikes in raw strings."""

    def __init__(self, text, segments, file, cwd):
        self.text, self.cwd = text, cwd
        self.offsets, self.origins = [0], [(file, 1)]
        if cwd is not None:
            for part in segments:
                if part.kind != CODE:
                    continue
                # The quoted file name itself belongs to the next lexer segment.
                for start in LINE_START.finditer(text, part.start, part.end):
                    line = LINE_MAP.match(text, start.start())
                    if line:
                        self.offsets.append(text.find("\n", line.end()) + 1)
                        self.origins.append((line[2], int(line[1])))

    def at(self, pos, kind=""):
        index = bisect.bisect_right(self.offsets, pos) - 1
        name, number = self.origins[index]
        if index:
            name = self.cwd / json.loads(name)
        number += self.text.count("\n", self.offsets[index], pos)
        start = self.text.rfind("\n", 0, pos) + 1
        column = len(self.text[start:pos].encode()) + 1
        return Site(name.resolve(), number, column, kind)


def verify_expansion(text, file, cwd, sites):
    """An outer macro can discard a whole clause or turn it into a string."""
    segments = lex(text)
    locations = Locations(text, segments, file, cwd)
    remaining = Counter((s.file, s.line, s.kind) for s in sites)
    for part in segments:
        if part.kind == CODE:
            for match in TOKEN.finditer(text, part.start, part.end):
                s = locations.at(match.start())
                key = s.file, s.line, match[1]
                if remaining[key]:
                    remaining[key] -= 1
    for s in sites:
        if remaining[s.file, s.line, s.kind]:
            raise Incomplete(f"{s}: {s.kind} lost or moved during macro expansion")


def expose(text: str, file: Path, *, cwd: Path | None = None) -> tuple[str, list[Site]]:
    """In GCC directives-only output (cwd supplied), honor genuine line maps only."""
    if not PREFIX.search(text):
        return text, []
    segments = lex(text)
    locations = Locations(text, segments, file, cwd)
    comments, shadow = [], None
    for part in segments:
        if part.kind == CODE:
            if macro := MACRO.search(text, part.start, part.end):
                shadow = macro
            if split := SPLIT_DELIMITER.search(text, part.start, part.end):
                raise Incomplete(f"{locations.at(split.start())}: unsupported split comment delimiter")
        elif part.kind in COMMENTS and (prefix := PREFIX.match(text, part.start)):
            comments.append((part, prefix.end()))

    sites, pieces = [], []
    cursor = i = 0
    while i < len(comments):
        part, begin = comments[i]
        # Accept a formatter inserting a space before %, without reserving
        # unrelated prose such as date formatting documentation ("// %a ...").
        if begin > part.start + 3 and not FORMATTED.match(text, begin, part.end):
            i += 1
            continue
        if shadow:
            raise Incomplete(f"{locations.at(shadow.start())}: macro shadows {shadow[1]}")
        where = locations.at(part.start)
        first_body = begin
        body = ""
        while True:
            part, begin = comments[i]
            i += 1
            start = text.rfind("\n", 0, part.start) + 1
            previous = text.rfind("\n", 0, start - 1) + 1
            if start and text[previous:start].rstrip().endswith("\\"):
                raise Incomplete(f"{where}: marker on a spliced line")
            if text[start:part.start].lstrip().startswith(("#", "%:")):
                raise Incomplete(f"{where}: marker in a preprocessing directive")
            block = part.kind == BLOCK_COMMENT
            payload = text[begin:part.end - 2 if block else part.end]
            if not part.terminated or (not block and "\n" in payload) or re.search(r"\\[ \t]*(?:\r?\n|$)", payload):
                raise Incomplete(f"{where}: unterminated or spliced marker")
            body += payload
            pieces.extend((text[cursor:part.start], re.sub(r"\S", " ", text[part.start:begin]), payload))
            if block:
                pieces.append("  ")
            cursor = part.end
            kind = envelope(body, where)
            if kind:
                break
            if block or i == len(comments) or comments[i][0].kind != LINE_COMMENT or not re.fullmatch(
                r"\r?\n[ \t]*", text[cursor:comments[i][0].start]
            ):
                raise Incomplete(f"{where}: unfinished contract, continue on the next //% line")
            body += "\n"
        # The keyword, not the delimiter, is the compiler's diagnostic site.
        sites.append(locations.at(first_body + KEYWORD.match(body).start(1), kind))
    pieces.append(text[cursor:])
    return "".join(pieces), sites
