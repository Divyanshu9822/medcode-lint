"""Chooses which files of a project to read."""

import os
import re
from collections.abc import Iterator
from fnmatch import fnmatch
from pathlib import Path

FILE_TYPES = frozenset(
    [
        ".py",
        ".sql",
        ".json",
        ".yaml",
        ".yml",
        ".toml",
        ".csv",
        ".tsv",
        ".js",
        ".jsx",
        ".mjs",
        ".ts",
        ".tsx",
        ".vue",
        ".java",
        ".kt",
        ".cs",
        ".go",
        ".rb",
        ".php",
        ".rs",
        ".swift",
        ".scala",
        ".r",
        ".sas",
        ".cql",
        ".xml",
        ".do",
    ]
)
NEVER = frozenset(["node_modules", "vendor", "venv", "dist", "build", "target", "__pycache__"])
TEST_FOLDERS = frozenset(
    [
        "test",
        "tests",
        "__tests__",
        "spec",
        "specs",
        "fixtures",
        "__fixtures__",
        "mocks",
        "__mocks__",
        "snapshots",
        "__snapshots__",
        "e2e",
        "testdata",
        "test-data",
        "test_data",
        "sample",
        "samples",
        "sample-data",
        "sample_data",
        "example",
        "examples",
    ]
)
TEST_FILE = re.compile(
    r"^(test_|conftest)|[._-](test|tests|spec|mock|fixture)s?\.\w+$|Tests?\.\w+$"
)


def project_files(root: Path, skip: tuple[str, ...], skip_tests: bool) -> Iterator[Path]:
    if root.is_file():
        yield root
        return
    for folder, folders, names in os.walk(root):
        here = Path(folder)
        folders[:] = sorted(
            name
            for name in folders
            if not name.startswith(".")
            and name not in NEVER
            and not (skip_tests and name.lower() in TEST_FOLDERS)
            and not is_skipped((here / name).relative_to(root), skip)
        )
        for name in sorted(names):
            path = here / name
            if (
                path.suffix.lower() in FILE_TYPES
                and not path.is_symlink()
                and not (skip_tests and TEST_FILE.search(name))
                and not is_skipped(path.relative_to(root), skip)
            ):
                yield path


def is_skipped(path: Path, skip: tuple[str, ...]) -> bool:
    text = path.as_posix()
    return any(text == p.strip("/") or fnmatch(text, p) for p in skip)
