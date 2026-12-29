"""The official files the code lists are built from, as listed in sources.toml."""

import hashlib
import io
import tomllib
import urllib.request
import zipfile
from dataclasses import dataclass
from datetime import date
from pathlib import Path

HERE = Path(__file__).parent
SOURCES = HERE / "sources.toml"
CACHE = HERE.parent / ".cache"
USER_AGENT = "Mozilla/5.0 (compatible; medcode-lint)"


@dataclass(frozen=True)
class Source:
    url: str
    sha256: str
    effective: date | None = None


def load(path: Path = SOURCES) -> tuple[list[Source], list[Source]]:
    content = tomllib.loads(path.read_text())
    releases = [Source(r["url"], r["sha256"], r["effective"]) for r in content["release"]]
    conversions = [Source(c["url"], c["sha256"]) for c in content["conversion"]]
    return sorted(releases, key=lambda r: r.effective), conversions


def download(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def fetch(source: Source) -> bytes:
    cached = CACHE / source.sha256
    if cached.exists():
        return cached.read_bytes()
    content = download(source.url)
    found = hashlib.sha256(content).hexdigest()
    if found != source.sha256:
        raise ValueError(f"{source.url} has changed: expected {source.sha256}, got {found}")
    CACHE.mkdir(exist_ok=True)
    cached.write_bytes(content)
    return content


def texts(content: bytes) -> dict[str, str]:
    """Text files in a download, by lower case name. A download may also be one plain text file."""
    if not zipfile.is_zipfile(io.BytesIO(content)):
        return {"order.txt": _decode(content)}
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        return {
            name.lower(): _decode(archive.read(name))
            for name in archive.namelist()
            if name.lower().endswith((".txt", ".csv"))
        }


def _decode(content: bytes) -> str:
    try:
        return content.decode("utf-8-sig")
    except UnicodeDecodeError:
        return content.decode("cp1252")
