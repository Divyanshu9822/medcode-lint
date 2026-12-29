"""Checks every file of a project against the code lists."""

from codecs import BOM_UTF16_BE, BOM_UTF16_LE
from collections import defaultdict
from collections.abc import Hashable, Mapping
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Generic, TypeVar

from medcode_lint.codebook import FULL_LENGTH, Added, Codebook, Discontinued, Reworded, plain_words
from medcode_lint.finder import Place, find_codes
from medcode_lint.settings import Settings
from medcode_lint.walk import project_files

MAX_BYTES = 20_000_000
LIST_SIZE = 1_000
MOSTLY_SHORT = 0.01
NEARBY = 200

T = TypeVar("T", bound=Hashable)


@dataclass(frozen=True)
class Location:
    file: str
    line: int
    column: int


@dataclass(frozen=True)
class Finding(Generic[T]):
    about: T
    locations: tuple[Location, ...]


@dataclass(frozen=True)
class OldList:
    """A file that holds a long list of codes, reported once instead of code by code."""

    file: str
    codes: int
    closest: date
    discontinued: tuple[str, ...]
    place: Location


@dataclass
class Result:
    files: int = 0
    codes: int = 0
    old_lists: list[OldList] = field(default_factory=list)
    discontinued: list[Finding[Discontinued]] = field(default_factory=list)
    ending: list[Finding[Discontinued]] = field(default_factory=list)
    beside_replacement: list[Finding[Discontinued]] = field(default_factory=list)
    missing: list[Finding[Added]] = field(default_factory=list)
    reworded: list[Finding[Reworded]] = field(default_factory=list)
    unread: list[str] = field(default_factory=list)

    @property
    def has_errors(self) -> bool:
        return bool(self.discontinued or self.old_lists)


class Scanner:
    def __init__(
        self, settings: Settings, codebook: Codebook, changed: Mapping[str, set[int]] | None
    ) -> None:
        self.day = settings.day
        self.settings = settings
        self.codebook = codebook
        self.changed = changed
        self.result = Result()
        self._seen: set[str] = set()
        self._found: dict[str, dict[Hashable, list[Location]]] = defaultdict(
            lambda: defaultdict(list)
        )

    def scan(self, root: Path) -> Result:
        for path in project_files(root, self.settings.skip, self.settings.skip_tests):
            name = path.name if path == root else path.relative_to(root).as_posix()
            if self.changed is not None and not self.changed.get(name):
                continue
            text = _read(path)
            if text is None:
                self.result.unread.append(name)
            else:
                self.result.files += 1
                self._check(name, text)
        self.result.codes = len(self._seen)
        for kind, groups in self._found.items():
            ordered = sorted(groups, key=lambda about: about.code)
            setattr(self.result, kind, [Finding(a, tuple(groups[a])) for a in ordered])
        return self.result

    def _check(self, name: str, text: str) -> None:
        codes = find_codes(text, self.codebook)
        present = set(codes)
        self._seen |= present
        checked = {
            code: kept
            for code, places in codes.items()
            if code not in self.settings.ignored and (kept := self._on_changed_lines(name, places))
        }
        old = {
            code: gone
            for code in checked
            if (gone := self.codebook.discontinued(code, self.day)) is not None
        }
        beside = {c for c, gone in old.items() if not present.isdisjoint(gone.replacements)}

        if len(codes) >= LIST_SIZE:
            self._check_list(name, codes, {c: checked[c] for c in sorted(old.keys() - beside)})
            return
        for code, gone in old.items():
            kind = "beside_replacement" if code in beside else "discontinued"
            self._add(kind, gone, name, checked[code])
        for code, places in checked.items():
            if ending := self.codebook.ending(code, self.day):
                self._add("ending", ending, name, places)
            self._check_wording(code, name, text, places)
        for added in self.codebook.added_to_group(present, self.day):
            last = self._on_changed_lines(name, codes[added.siblings[-1]])
            if last and added.code not in self.settings.ignored:
                self._add("missing", added, name, last[:1])

    def _on_changed_lines(self, name: str, places: list[Place]) -> list[Place]:
        if self.changed is None:
            return places
        return [place for place in places if place.line in self.changed[name]]

    def _check_list(
        self, name: str, codes: dict[str, list[Place]], old: dict[str, list[Place]]
    ) -> None:
        # The official tables leave out the seventh character, so its absence says nothing there.
        if sum(len(code) == FULL_LENGTH for code in codes) < len(codes) * MOSTLY_SHORT:
            old = {c: at for c, at in old.items() if not self._only_needs_seventh(c)}
        if old:
            closest = self.codebook.closest_release(set(codes), self.day)
            first = min((at[0] for at in old.values()), key=lambda place: place.offset)
            place = Location(name, first.line, first.column)
            self.result.old_lists.append(OldList(name, len(codes), closest, tuple(old), place))

    def _only_needs_seventh(self, code: str) -> bool:
        replacements = self.codebook.replacements(code, self.day)
        return bool(replacements) and all(len(new) == FULL_LENGTH for new in replacements)

    def _check_wording(self, code: str, name: str, text: str, places: list[Place]) -> None:
        if not self.codebook.is_current(code, self.day):
            return
        for reworded in self.codebook.rewordings(code, self.day):
            using = [p for p in places if _uses_old_title(reworded, text, p.offset)]
            if using:
                self._add("reworded", reworded, name, using)

    def _add(self, kind: str, about: Hashable, name: str, places: list[Place]) -> None:
        self._found[kind][about].extend(Location(name, p.line, p.column) for p in places)


def scan(
    root: Path,
    settings: Settings,
    codebook: Codebook,
    changed: Mapping[str, set[int]] | None = None,
) -> Result:
    """Checks a project. With changed lines, only what is on those lines is reported."""
    return Scanner(settings, codebook, changed).scan(root)


def _uses_old_title(reworded: Reworded, text: str, offset: int) -> bool:
    nearby = plain_words(text[max(0, offset - NEARBY) : offset + NEARBY + len(reworded.old)])
    return plain_words(reworded.old) in nearby and plain_words(reworded.new) not in nearby


def _read(path: Path) -> str | None:
    try:
        if path.stat().st_size > MAX_BYTES:
            return None
        content = path.read_bytes()
    except OSError:
        return None
    encoding = "utf-16" if content.startswith((BOM_UTF16_LE, BOM_UTF16_BE)) else "utf-8-sig"
    text = content.decode(encoding, errors="replace")
    return text.replace("\r\n", "\n").replace("\r", "\n")
