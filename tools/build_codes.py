"""Builds the code history that ships with medcode-lint from the official yearly files."""

import csv
import gzip
import io
import json
import re
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from sources import fetch, load, texts

OUTPUT = Path(__file__).parent.parent / "src/medcode_lint/data/icd10cm.json.gz"
CODE = re.compile(r"\b[A-Z][0-9][0-9A-Z](?:\.[0-9A-Z]{1,4})?\b")
COUNTS = re.compile(r"(\d+) codes in .*?(\d+) codes in .*?(\d+) additions\s+(\d+) deletions", re.S)
BILLABLE, HEADING, REMOVED = 1, 0, -1


def parse_order_file(text: str) -> dict[str, tuple[int, str]]:
    """Code to (billable, title). The columns are fixed by the official layout."""
    codes = {}
    for line in text.splitlines():
        if line[:5].isdigit():
            codes[line[6:14].strip()] = (int(line[14]), line[77:].strip())
    return codes


def order_file(files: dict[str, str]) -> dict[str, tuple[int, str]]:
    names = [n for n in files if "order" in n and "addenda" not in n]
    if len(names) != 1:
        raise ValueError(f"expected one order file, found {names}")
    return parse_order_file(files[names[0]])


def official_counts(files: dict[str, str]) -> tuple[int, int, int] | None:
    """Billable codes in total, added and deleted, as the release itself reports them."""
    for name, text in files.items():
        if "order" in name and "addenda" in name:
            found = COUNTS.search(text)
            if found:
                _, total, added, deleted = map(int, found.groups())
                return total, added, deleted
    return None


def check_counts(
    effective: object,
    counts: tuple[int, int, int],
    earlier: list[dict[str, tuple[int, str]]],
    release: dict[str, tuple[int, str]],
) -> None:
    """Mid-year files sometimes count from last October and sometimes from the year before."""
    new = _billable(release)
    ours = [(len(new), len(new - old), len(old - new)) for old in map(_billable, earlier)]
    if counts not in ours:
        raise ValueError(f"{effective}: official total, added, deleted {counts} but found {ours}")


def _billable(release: dict[str, tuple[int, str]]) -> set[str]:
    return {code for code, (billable, _) in release.items() if billable}


def history(releases: list[dict[str, tuple[int, str]]]) -> dict[str, list[list]]:
    """For each code, the releases where it changed: [release number, status, title]."""
    codes: dict[str, list[list]] = defaultdict(list)
    previous: dict[str, tuple[int, str]] = {}
    for number, release in enumerate(releases):
        for code, entry in release.items():
            if previous.get(code) != entry:
                codes[code].append([number, *entry])
        for code in previous.keys() - release.keys():
            codes[code].append([number, REMOVED, ""])
        previous = release
    return dict(sorted(codes.items()))


def replacements(tables: list[str]) -> dict[str, list[str]]:
    """Old code to the codes that took its place, from the official conversion tables."""
    found: dict[str, set[str]] = defaultdict(set)
    for table in tables:
        for row in csv.reader(io.StringIO(table)):
            if len(row) < 3 or not CODE.fullmatch(row[0].strip()):
                continue
            new = row[0].strip().replace(".", "")
            for old in CODE.findall(row[2]):
                if old.replace(".", "") != new:
                    found[old.replace(".", "")].add(new)
    return {old: sorted(new) for old, new in sorted(found.items())}


def build() -> dict:
    releases, conversions = load()
    with ThreadPoolExecutor(4) as pool:
        files = [texts(c) for c in pool.map(fetch, releases)]
        tables = [texts(c) for c in pool.map(fetch, conversions)]
    lists = [order_file(f) for f in files]
    for number in range(1, len(lists)):
        counts = official_counts(files[number])
        if counts:
            recent = lists[max(0, number - 4) : number]
            check_counts(releases[number].effective, counts, recent, lists[number])
    return {
        "system": "ICD-10-CM",
        "edition": "US",
        "releases": [r.effective.isoformat() for r in releases],
        "codes": history(lists),
        "replacements": replacements([t for table in tables for t in table.values()]),
    }


def main() -> int:
    content = json.dumps(build(), separators=(",", ":"), ensure_ascii=False).encode()
    OUTPUT.write_bytes(gzip.compress(content, 9, mtime=0))
    print(f"{OUTPUT.name}: {OUTPUT.stat().st_size / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
