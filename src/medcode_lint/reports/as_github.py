"""Marks problems on the lines of a pull request, and fills the job summary."""

import html
import secrets

from medcode_lint.reports.problems import ERROR, NOTE, Problem, problems
from medcode_lint.scan import Result

MOST_MARKS = 10  # GitHub shows ten errors and ten notices for each step.


def render(result: Result, text: str, base: str) -> str:
    found = list(problems(result))
    marks = [
        _mark(problem, base)
        for level in (ERROR, NOTE)
        for problem in [p for p in found if p.level == level][:MOST_MARKS]
    ]
    # File names in the report must not be read as commands to GitHub.
    token = secrets.token_hex(16)
    return "\n".join([f"::stop-commands::{token}", text, f"::{token}::", *marks])


def summary(text: str) -> str:
    return f"## medcode-lint\n\n<pre>{html.escape(text)}</pre>\n"


def message(level: str, text: str) -> str:
    return f"::{level}::{_escaped(text)}"


def _mark(problem: Problem, base: str) -> str:
    command = "error" if problem.level == ERROR else "notice"
    place = problem.place
    details = {
        "file": base + place.file,
        "line": str(place.line),
        "col": str(place.column),
        "title": problem.title,
    }
    written = ",".join(f"{key}={_escaped_detail(value)}" for key, value in details.items())
    return f"::{command} {written}::{_escaped(problem.message)}"


def _escaped(text: str) -> str:
    return text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def _escaped_detail(text: str) -> str:
    return _escaped(text).replace(":", "%3A").replace(",", "%2C")
