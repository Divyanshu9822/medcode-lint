import argparse
import sys
from collections.abc import Sequence
from dataclasses import replace
from datetime import date
from pathlib import Path

from medcode_lint import __version__
from medcode_lint.codebook import Codebook
from medcode_lint.reports import as_json, as_text
from medcode_lint.scan import scan
from medcode_lint.settings import FILE_NAME, find_settings, read_settings

CLEAN, FOUND, FAILED = 0, 1, 2


def main(arguments: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(arguments)
    try:
        return _scan(args)
    except (OSError, ValueError) as error:
        print(f"medcode-lint: {error}", file=sys.stderr)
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
    result = scan(root, settings, codebook)
    render = as_json.render if args.json else as_text.render
    print(render(result, codebook, settings.day).rstrip("\n"))

    if settings.day >= next_release(codebook.releases[-1]):
        print(
            f"medcode-lint: the newest code list here is from {codebook.releases[-1]}. "
            "Update medcode-lint to check against the latest one.",
            file=sys.stderr,
        )
    return FOUND if result.has_errors else CLEAN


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
    command.add_argument("--json", action="store_true", help="print the result as JSON")
    return parser


if __name__ == "__main__":
    sys.exit(main())
