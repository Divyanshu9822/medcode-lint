import argparse
import os
import sys
from collections.abc import Sequence
from dataclasses import replace
from datetime import date
from pathlib import Path

from medcode_lint import __version__
from medcode_lint.changes import changed_lines
from medcode_lint.codebook import Codebook
from medcode_lint.reports import as_github, as_json, as_sarif, as_text
from medcode_lint.scan import scan
from medcode_lint.settings import FILE_NAME, find_settings, read_settings

CLEAN, FOUND, FAILED = 0, 1, 2


def main(arguments: Sequence[str] | None = None) -> int:
    # Windows pipes and odd file names would otherwise stop the report halfway.
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    args = _parser().parse_args(arguments)
    try:
        return _scan(args)
    except (OSError, ValueError) as error:
        _tell("error", str(error), args.github)
        return FAILED


def _scan(args: argparse.Namespace) -> int:
    root: Path = args.path
    if not root.exists():
        raise ValueError(f"{root} does not exist")
    folder = root if root.is_dir() else root.parent
    settings = read_settings(args.settings) if args.settings else find_settings(folder)
    if args.date:
        settings = replace(settings, check_date=args.date)

    codebook = Codebook.load()
    changed = changed_lines(folder, args.changed_since) if args.changed_since else None
    result = scan(root, settings, codebook, changed)

    base = _from_here(folder)
    if args.sarif:
        args.sarif.write_text(as_sarif.render(result, base), encoding="utf-8")
    if args.json:
        print(as_json.render(result, codebook, settings.day), end="")
    else:
        text = as_text.render(result, codebook, settings.day)
        print(as_github.render(result, text, base) if args.github else text)
        if args.github and (summary := os.environ.get("GITHUB_STEP_SUMMARY")):
            with open(summary, "a", encoding="utf-8", errors="backslashreplace") as file:
                file.write(as_github.summary(text))

    if settings.day >= next_release(codebook.releases[-1]):
        _tell(
            "warning",
            f"the newest code list here is from {codebook.releases[-1]}. "
            "Update medcode-lint to check against the latest one.",
            args.github,
        )
    return FOUND if result.has_errors else CLEAN


def _tell(level: str, message: str, github: bool) -> None:
    message = f"medcode-lint: {message}"
    print(as_github.message(level, message) if github else message, file=sys.stderr)


def _from_here(folder: Path) -> str:
    """What to put before a file name so that it is found from the current folder."""
    try:
        path = Path(os.path.relpath(folder)).as_posix()
    except ValueError:  # another drive on Windows
        path = folder.resolve().as_posix()
    return "" if path == "." else f"{path}/"


def next_release(newest: date) -> date:
    """Lists change on 1 October, and sometimes on 1 April."""
    return date(newest.year, 10, 1) if newest.month < 10 else date(newest.year + 1, 4, 1)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="medcode-lint", description="Finds discontinued US medical codes in your software."
    )
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(required=True, metavar="command")
    command = commands.add_parser("scan", help="check a project folder or one file")
    command.add_argument("path", type=Path, nargs="?", default=Path("."))
    command.add_argument(
        "--date",
        type=date.fromisoformat,
        help="check against the list for this day, such as 2027-04-01 (default: today)",
    )
    command.add_argument("--settings", type=Path, help=f"settings file (default: {FILE_NAME})")
    command.add_argument(
        "--changed-since",
        metavar="COMMIT",
        help="only report lines added since this git branch or commit, such as origin/main",
    )
    output = command.add_mutually_exclusive_group()
    output.add_argument("--json", action="store_true", help="print the result as JSON")
    output.add_argument("--github", action="store_true", help="mark lines in a GitHub pull request")
    command.add_argument("--sarif", type=Path, metavar="FILE", help="also write a SARIF report")
    return parser


if __name__ == "__main__":
    sys.exit(main())
