"""Checks every file of a project against the code lists."""

from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from medcode_lint.codebook import Codebook, Discontinued
from medcode_lint.finder import find_codes
from medcode_lint.settings import Settings
from medcode_lint.walk import project_files

MAX_BYTES = 20_000_000


@dataclass(frozen=True)
class Location:
    file: str
    line: int
    column: int


@dataclass(frozen=True)
class Finding:
    code: Discontinued
    locations: tuple[Location, ...]


@dataclass
class Result:
    files: int = 0
    codes: int = 0
    findings: list[Finding] = field(default_factory=list)
    kept: list[Finding] = field(default_factory=list)
    unread: list[str] = field(default_factory=list)


def scan(root: Path, settings: Settings, codebook: Codebook) -> Result:
    result = Result()
    seen: set[str] = set()
    problems: dict[Discontinued, list[Location]] = defaultdict(list)
    kept: dict[Discontinued, list[Location]] = defaultdict(list)

    for path in project_files(root, settings.skip, settings.skip_tests):
        name = path.name if path == root else path.relative_to(root).as_posix()
        text = _read(path)
        if text is None:
            result.unread.append(name)
            continue
        result.files += 1
        codes = find_codes(text, codebook)
        seen.update(codes)
        for code, places in codes.items():
            old = codebook.discontinued(code, settings.day)
            if old is None or code in settings.ignored:
                continue
            # A list with both the old code and its replacement keeps the old one on purpose.
            on_purpose = any(new in codes for new in old.replacements)
            group = kept if on_purpose else problems
            group[old].extend(Location(name, p.line, p.column) for p in places)

    result.codes = len(seen)
    result.findings = _sorted(problems)
    result.kept = _sorted(kept)
    return result


def _read(path: Path) -> str | None:
    try:
        if path.stat().st_size > MAX_BYTES:
            return None
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def _sorted(groups: dict[Discontinued, list[Location]]) -> list[Finding]:
    return [Finding(old, tuple(groups[old])) for old in sorted(groups, key=lambda o: o.code)]
