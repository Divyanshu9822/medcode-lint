"""Finds the lines a branch added, so that only new problems are reported."""

import re
import subprocess
from pathlib import Path

from medcode_lint.walk import FILE_TYPES

HUNK = re.compile(r"@@ -\S+ \+(\d+)(?:,(\d+))? @@")
ESCAPED = re.compile(r"\\(.)")
ESCAPES = {"t": "\t", "n": "\n", "r": "\r"}


def changed_lines(folder: Path, since: str) -> dict[str, set[int]]:
    """The added or edited lines of every file under the folder, compared with a git commit."""
    commit = _git(folder, "rev-parse", "--verify", "--end-of-options", f"{since}^{{commit}}")
    start = _git(folder, "merge-base", commit.strip(), "HEAD").strip()
    return parse(
        _git(
            folder,
            *("-c", "core.quotePath=false", "diff", "--unified=0", "--no-color", "--text"),
            *("--no-ext-diff", "--no-textconv", "--find-renames", "--diff-filter=d", "--relative"),
            *("--src-prefix=a/", "--dst-prefix=b/", start, "--"),
            *(f":(icase)*{ending}" for ending in sorted(FILE_TYPES)),
        )
    )


def parse(diff: str) -> dict[str, set[int]]:
    changed: dict[str, set[int]] = {}
    lines: set[int] = set()
    in_header = False
    for line in diff.split("\n"):
        if line.startswith("diff --git "):
            in_header = True
        elif in_header and line.startswith("+++ "):
            lines = changed.setdefault(_file_name(line[4:]), set())
        elif match := HUNK.match(line):
            in_header = False
            first, count = int(match[1]), int(match[2] or 1)
            lines.update(range(first, first + count))
    return changed


def _file_name(written: str) -> str:
    written = written.rstrip("\t")
    if written.startswith('"'):
        written = ESCAPED.sub(lambda m: ESCAPES.get(m[1], m[1]), written[1:-1])
    return written.removeprefix("b/")


def _git(folder: Path, *arguments: str) -> str:
    done = subprocess.run(["git", "-C", str(folder), *arguments], capture_output=True)
    if done.returncode:
        reason = done.stderr.decode("utf-8", "replace").strip()
        raise ValueError(f"could not compare with git: {reason or 'no shared history'}")
    return done.stdout.decode("utf-8", "replace")
