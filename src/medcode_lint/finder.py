"""Finds diagnosis codes in the text of a file."""

import re
from bisect import bisect_left
from collections import defaultdict
from collections.abc import Container
from dataclasses import dataclass

# Each pattern starts with the letter and only then looks behind it, which is much faster.
DOTTED = re.compile(
    r"([A-Z](?<![A-Za-z0-9.].)[0-9][0-9A-Z]\.[0-9A-Z]{1,4})(?![A-Za-z0-9]|\.[0-9]|[.]?[%*])"
)
PLAIN = re.compile(
    r"""([A-Z](?<![^"',;|\t \n].)[0-9][0-9A-Z]{2,5})(?=["',;|\t\r ]|$)""", re.MULTILINE
)
SHORT = re.compile(r"""([A-Z](?<![^"',;|\t\n].)[0-9][0-9A-Z])(?=["',;|\t\r]|$)""", re.MULTILINE)
PREFIX_CHECK = re.compile(r"""(starts_?with|has_?prefix)\s*\(\s*["']$""", re.IGNORECASE)
MENTIONS_CODES = re.compile(r"icd|diagnos|\bdx", re.IGNORECASE)
IGNORE = "medcode-lint: ignore"

FEW_CODES = 3
ENOUGH_PLAIN_CODES = 8
MOSTLY_KNOWN = 0.8


@dataclass(frozen=True)
class Place:
    line: int
    column: int
    offset: int


def find_codes(text: str, known: Container[str]) -> dict[str, list[Place]]:
    """Known codes, without their dot, and where they are.

    E11.9 could also be a part number or a version, so a file needs a few known codes, or some
    mention of diagnoses, before any of them count. Codes written without the dot look like many
    other things and need stronger evidence. Codes of three characters, such as R05, are only read
    from files that already passed.
    """
    dotted = _matches(DOTTED, text)
    real = {code: starts for code, starts in dotted.items() if code in known}
    if real:
        trusted = len(real) >= FEW_CODES or MENTIONS_CODES.search(text)
        return _with_short(real, text, known) if trusted else {}

    plain = _matches(PLAIN, text)
    real = {code: starts for code, starts in plain.items() if code in known}
    enough = len(real) >= ENOUGH_PLAIN_CODES and len(real) >= MOSTLY_KNOWN * len(plain)
    return _with_short(real, text, known) if enough else {}


def _with_short(
    real: dict[str, list[int]], text: str, known: Container[str]
) -> dict[str, list[Place]]:
    short = {code: starts for code, starts in _matches(SHORT, text).items() if code in known}
    return _places({**real, **short}, text)


def _matches(pattern: re.Pattern[str], text: str) -> dict[str, list[int]]:
    found = defaultdict(list)
    for match in pattern.finditer(text):
        start = match.start(1)
        if not PREFIX_CHECK.search(text, max(0, start - 20), start):
            found[match[1].replace(".", "")].append(start)
    return found


def _places(codes: dict[str, list[int]], text: str) -> dict[str, list[Place]]:
    ends = [match.start() for match in re.finditer(r"\n|\Z", text)]
    ignored = {bisect_left(ends, m.start()) for m in re.finditer(re.escape(IGNORE), text)}
    found = {}
    for code, starts in codes.items():
        places = []
        for start in starts:
            line = bisect_left(ends, start)
            if line not in ignored:
                before = ends[line - 1] if line else -1
                places.append(Place(line + 1, start - before, start))
        if places:
            found[code] = places
    return found
