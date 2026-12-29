"""Looks for official code lists that sources.toml does not have yet, and adds them."""

import hashlib
import re
import sys
from datetime import date
from urllib.parse import urljoin

from sources import SOURCES, download, load

PAGE = "https://www.cms.gov/medicare/coding-billing/icd-10-codes"
LINK = re.compile(r'href="([^"]+\.zip[^"]*)"')
YEARLY = re.compile(r"/(20\d\d)-code-descriptions-tabular-order")
APRIL = re.compile(r"/april-1-(20\d\d)-code-descriptions-tabular-order")
CONVERSION = re.compile(r"/(20\d\d)-conversion-table|icd-10-cm-conversion-table-fy(20\d\d)")


def effective_date(url: str) -> date | None:
    """The 2028 list starts in October 2027. The April 2028 list starts in April 2028."""
    if match := APRIL.search(url):
        return date(int(match[1]), 4, 1)
    if match := YEARLY.search(url):
        return date(int(match[1]) - 1, 10, 1)
    return None


def conversion_year(url: str) -> int | None:
    match = CONVERSION.search(url)
    return int(match[1] or match[2]) if match else None


def new_entries(page: str) -> list[tuple[str, date | None]]:
    releases, conversions = load()
    newest = max(r.effective for r in releases)
    newest_table = max(filter(None, (conversion_year(c.url) for c in conversions)))
    known = {source.url for source in [*releases, *conversions]}

    links = [urljoin(PAGE, link) for link in dict.fromkeys(LINK.findall(page))]
    found = []
    for url in links:
        if url in known:
            continue
        starts = effective_date(url)
        if starts and starts > newest:
            found.append((url, starts))
        elif (conversion_year(url) or 0) >= newest_table and "pcs" not in url:
            found.append((url, None))
    return sorted(found, key=lambda entry: entry[1] or date.max)


def as_toml(url: str, starts: date | None, sha256: str) -> str:
    head = f"[[release]]\neffective = {starts}" if starts else "[[conversion]]"
    return f'\n{head}\nurl = "{url}"\nsha256 = "{sha256}"\n'


def main() -> int:
    page = download(PAGE).decode("utf-8", errors="replace")
    if not YEARLY.search(page):
        raise SystemExit("no code lists found on the CMS page, its layout may have changed")
    for url, starts in new_entries(page):
        sha256 = hashlib.sha256(download(url)).hexdigest()
        with SOURCES.open("a") as sources:
            sources.write(as_toml(url, starts, sha256))
        print(f"added {url}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
