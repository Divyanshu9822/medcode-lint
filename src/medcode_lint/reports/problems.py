"""Every finding as a flat list with one entry per line of code, for GitHub and SARIF."""

from collections.abc import Callable, Iterator
from dataclasses import dataclass

from medcode_lint.codebook import Added, Discontinued, Reworded, dotted
from medcode_lint.reports.words import count, shortened, written
from medcode_lint.scan import Finding, Location, OldList, Result

ERROR, NOTE = "error", "note"

RULES = {
    "discontinued-code": "Discontinued code",
    "old-code-list": "Old code list",
    "ending-code": "Code that the next update discontinues",
    "old-code-beside-new": "Discontinued code beside its replacement",
    "missing-code": "New code missing from a group",
    "old-wording": "Official wording has changed",
}


@dataclass(frozen=True)
class Problem:
    rule: str
    level: str
    title: str
    message: str
    place: Location


def problems(result: Result) -> Iterator[Problem]:
    for old in result.old_lists:
        yield Problem("old-code-list", ERROR, "Old code list", _old_list(old), old.place)
    yield from _each("discontinued-code", ERROR, result.discontinued, _discontinued)
    yield from _each("ending-code", NOTE, result.ending, _ending)
    yield from _each("old-code-beside-new", NOTE, result.beside_replacement, _beside)
    yield from _each("missing-code", NOTE, result.missing, _missing)
    yield from _each("old-wording", NOTE, result.reworded, _reworded)


def _each(
    rule: str, level: str, findings: list[Finding], describe: Callable[..., tuple[str, str]]
) -> Iterator[Problem]:
    for finding in findings:
        title, message = describe(finding.about)
        for place in finding.locations:
            yield Problem(rule, level, title, message, place)


def _old_list(old: OldList) -> str:
    return (
        f"This file holds {old.codes:,} codes and looks closest to the list of "
        f"{written(old.closest)}. {count(len(old.discontinued), 'discontinued code')}: "
        f"{shortened(old.discontinued)}."
    )


def _discontinued(old: Discontinued) -> tuple[str, str]:
    title = f"{dotted(old.code)} is discontinued"
    return title, f"{old.title}. Discontinued from {written(old.since)}. {_replaced(old)}"


def _ending(old: Discontinued) -> tuple[str, str]:
    title = f"{dotted(old.code)} stops on {written(old.since)}"
    return title, f"{old.title}. {_replaced(old)}"


def _beside(old: Discontinued) -> tuple[str, str]:
    title = f"{dotted(old.code)} is discontinued, its replacement is in this file"
    return title, f"Discontinued from {written(old.since)}. Fine if you need both for past years."


def _missing(new: Added) -> tuple[str, str]:
    title = f"{dotted(new.code)} may be missing here"
    return title, f"{new.title}. Added on {written(new.since)} to a group this file covers."


def _reworded(changed: Reworded) -> tuple[str, str]:
    title = f"{dotted(changed.code)} has new official wording"
    return title, f'Now "{changed.new}", was "{changed.old}".'


def _replaced(old: Discontinued) -> str:
    if not old.replacements:
        return "The official tables name no replacement."
    return f"Replaced by {shortened(old.replacements)}."
