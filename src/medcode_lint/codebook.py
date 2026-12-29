"""What each code meant, and whether it could be billed, on a given day."""

import gzip
import json
import re
from bisect import bisect_right
from collections import defaultdict
from collections.abc import Set
from dataclasses import dataclass
from datetime import date
from functools import cached_property
from importlib.resources import files

BILLABLE, REMOVED = 1, -1
FULL_LENGTH = 7
SMALLEST_GROUP = 3


@dataclass(frozen=True)
class Discontinued:
    code: str
    title: str
    since: date
    replacements: tuple[str, ...]


@dataclass(frozen=True)
class Added:
    code: str
    title: str
    since: date
    siblings: tuple[str, ...]


@dataclass(frozen=True)
class Reworded:
    code: str
    old: str
    new: str


class Codebook:
    def __init__(self, content: dict) -> None:
        self.system: str = content["system"]
        self.edition: str = content["edition"]
        self.releases = [date.fromisoformat(d) for d in content["releases"]]
        self._codes: dict[str, list[list]] = content["codes"]
        self._replaced: dict[str, list[str]] = content["replacements"]
        self._current_codes: dict[int, frozenset[str]] = {}

    @classmethod
    def load(cls) -> "Codebook":
        packed = files("medcode_lint").joinpath("data/icd10cm.json.gz").read_bytes()
        return cls(json.loads(gzip.decompress(packed)))

    def __contains__(self, code: str) -> bool:
        return code in self._codes

    def codes(self, on: date) -> frozenset[str]:
        """Every code that can be billed on this day."""
        return self._current(self._release(on))

    def is_current(self, code: str, on: date) -> bool:
        return self._billable(code, self._release(on))

    def title(self, code: str, on: date) -> str:
        entry = self._entry(code, self._release(on))
        return entry[2] if entry else ""

    def discontinued(self, code: str, on: date) -> Discontinued | None:
        """Set when a code could be billed at some point before this day, and no longer can."""
        now = self._release(on)
        if self.is_current(code, on):
            return None
        changes = [e for e in self._codes.get(code, []) if e[0] <= now]
        last = max((i for i, e in enumerate(changes) if e[1] == BILLABLE), default=None)
        if last is None:
            return None
        since = self.releases[changes[last + 1][0]]
        return Discontinued(code, changes[last][2], since, self.replacements(code, on))

    def replacements(self, code: str, on: date) -> tuple[str, ...]:
        """Follows the official tables until it reaches codes that are current on this day."""
        found, seen, queue = set(), {code}, [code]
        while queue:
            current = queue.pop()
            for following in {*self._replaced.get(current, ()), *self._longer[current]} - seen:
                seen.add(following)
                if self.is_current(following, on):
                    found.add(following)
                else:
                    queue.append(following)
        return tuple(sorted(found))

    def ending(self, code: str, after: date) -> Discontinued | None:
        """Set when a code is fine on this day but a later list, already published, drops it."""
        if not self.is_current(code, after):
            return None
        later = (day for day in self.releases if day > after)
        return next((old for day in later if (old := self.discontinued(code, day))), None)

    def added_to_group(self, codes: Set[str], on: date) -> list[Added]:
        """New codes missing from a collection that has every older code of the same group."""
        now = self._release(on)
        found = []
        for group in sorted({code[:-1] for code in codes if len(code) > 3} - codes):
            for new in self._longer[group]:
                first = self._first_billable(new)
                if new in codes or not first or first > now or not self.is_current(new, on):
                    continue
                older = [c for c in self._longer[group] if self._billable(c, first - 1)]
                if len(older) >= SMALLEST_GROUP and codes.issuperset(older):
                    since = self.releases[first]
                    found.append(Added(new, self.title(new, on), since, tuple(older)))
        return found

    def rewordings(self, code: str, on: date) -> list[Reworded]:
        """Earlier official titles that differ from today's in more than punctuation."""
        current = self.title(code, on)
        now = self._release(on)
        older = {e[2] for e in self._codes[code] if e[0] <= now and e[2]}
        return [
            Reworded(code, title, current)
            for title in sorted(older)
            if plain_words(title) != plain_words(current)
        ]

    def closest_release(self, codes: Set[str], on: date) -> date:
        """The list a large collection of codes most looks like."""
        choices = range(self._release(on) + 1)
        whole = len(codes) >= len(self._current(choices[-1])) / 2
        divided = {code[:n] for code in codes for n in range(3, len(code))}
        listed = self._changing & codes
        absent = {c for c in self._changing - codes if whole and len(c) < FULL_LENGTH}

        def misfits(release: int) -> int:
            """Codes that did not exist yet, or were already split into codes the list lacks."""
            count = sum(self._billable(code, release) for code in absent)
            for code in listed:
                entry = self._entry(code, release)
                exists = entry is not None and entry[1] != REMOVED
                if not exists or (entry[1] != BILLABLE and code not in divided):
                    count += 1
            return count

        return self.releases[min(reversed(choices), key=misfits)]

    def _current(self, release: int) -> frozenset[str]:
        if release not in self._current_codes:
            valid = (c for c in self._codes if self._billable(c, release))
            self._current_codes[release] = frozenset(valid)
        return self._current_codes[release]

    def _billable(self, code: str, release: int) -> bool:
        entry = self._entry(code, release)
        return entry is not None and entry[1] == BILLABLE

    def _first_billable(self, code: str) -> int | None:
        return next((e[0] for e in self._codes[code] if e[1] == BILLABLE), None)

    def _release(self, on: date) -> int:
        number = bisect_right(self.releases, on) - 1
        if number < 0:
            raise ValueError(f"{self.system} starts on {self.releases[0]}, so {on} is too early")
        return number

    def _entry(self, code: str, release: int) -> list | None:
        entry = None
        for change in self._codes.get(code, []):
            if change[0] > release:
                break
            entry = change
        return entry

    @cached_property
    def _changing(self) -> frozenset[str]:
        """Codes that were added, changed or dropped at any point after the first list."""
        return frozenset(
            c for c, changes in self._codes.items() if len(changes) > 1 or changes[0][0]
        )

    @cached_property
    def _longer(self) -> dict[str, list[str]]:
        """Each code with the codes that are one character longer."""
        longer = defaultdict(list)
        for code in self._codes:
            longer[code[:-1]].append(code)
        return longer


def dotted(code: str) -> str:
    return f"{code[:3]}.{code[3:]}" if len(code) > 3 else code


def plain_words(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))
