"""What each code meant, and whether it could be billed, on a given day."""

import gzip
import json
from bisect import bisect_right
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from functools import cached_property
from importlib.resources import files

BILLABLE = 1


@dataclass(frozen=True)
class Discontinued:
    code: str
    title: str
    since: date
    replacements: tuple[str, ...]


class Codebook:
    def __init__(self, content: dict) -> None:
        self.system: str = content["system"]
        self.edition: str = content["edition"]
        self.releases = [date.fromisoformat(d) for d in content["releases"]]
        self._codes: dict[str, list[list]] = content["codes"]
        self._replaced: dict[str, list[str]] = content["replacements"]

    @classmethod
    def load(cls) -> "Codebook":
        packed = files("medcode_lint").joinpath("data/icd10cm.json.gz").read_bytes()
        return cls(json.loads(gzip.decompress(packed)))

    def __contains__(self, code: str) -> bool:
        return code in self._codes

    def is_current(self, code: str, on: date) -> bool:
        entry = self._entry(code, self._release(on))
        return entry is not None and entry[1] == BILLABLE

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
    def _longer(self) -> dict[str, list[str]]:
        """Each code with the codes that are one character longer."""
        longer = defaultdict(list)
        for code in self._codes:
            longer[code[:-1]].append(code)
        return longer


def dotted(code: str) -> str:
    return f"{code[:3]}.{code[3:]}" if len(code) > 3 else code
