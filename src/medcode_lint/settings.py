"""Reads medcode-lint.toml."""

import re
import tomllib
from dataclasses import dataclass, fields
from datetime import date
from pathlib import Path

FILE_NAME = "medcode-lint.toml"
TODAY = "today"
EDITIONS = ("US",)


@dataclass(frozen=True)
class Settings:
    edition: str = "US"
    check_date: str | date = TODAY
    skip: tuple[str, ...] = ()
    skip_tests: bool = True
    ignore_codes: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.edition not in EDITIONS:
            raise ValueError(f'edition "{self.edition}" is not supported, use "US"')
        if self.check_date != TODAY and type(self.check_date) is not date:
            raise ValueError('check_date must be "today" or a date such as 2027-04-01')
        if not isinstance(self.skip_tests, bool):
            raise ValueError("skip_tests must be true or false")

    @property
    def day(self) -> date:
        return date.today() if self.check_date == TODAY else self.check_date

    @property
    def ignored(self) -> frozenset[str]:
        return frozenset(re.sub(r"\W", "", code).upper() for code in self.ignore_codes)


def read_settings(path: Path) -> Settings:
    try:
        content = tomllib.loads(path.read_text(encoding="utf-8"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        raise ValueError(f"{path}: {error}") from error
    unknown = content.keys() - {f.name for f in fields(Settings)}
    if unknown:
        raise ValueError(f"{path}: unknown setting {', '.join(sorted(unknown))}")
    for name in ("skip", "ignore_codes"):
        value = content.get(name, [])
        if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
            raise ValueError(f"{path}: {name} must be a list of text values")
        content[name] = tuple(value)
    return Settings(**content)


def find_settings(folder: Path) -> Settings:
    path = folder / FILE_NAME
    return read_settings(path) if path.is_file() else Settings()
