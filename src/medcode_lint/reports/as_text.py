from collections.abc import Callable
from datetime import date

from medcode_lint.codebook import Added, Codebook, Discontinued, Reworded, dotted
from medcode_lint.reports.words import count, shortened, written
from medcode_lint.scan import Finding, OldList, Result

MOST_PLACES = 5
MOST_REPLACEMENTS = 6
MOST_NOTES = 10


def render(result: Result, codebook: Codebook, day: date) -> str:
    parts = [f"Checked {count(result.codes, 'code')} in {count(result.files, 'file')}."]
    if result.has_errors:
        parts.append("ERRORS")
        parts += [_old_list(old) for old in result.old_lists]
        parts += [_discontinued(finding, codebook, day) for finding in result.discontinued]
    notes = _notes(result, codebook, day)
    if notes:
        parts += ["NOTES", *notes]
    parts.append(_summary(result))
    if result.unread:
        parts.append(f"Too large or not readable: {', '.join(result.unread)}.")
    return "\n\n".join(parts)


def _summary(result: Result) -> str:
    if not result.has_errors:
        return "No discontinued codes found."
    found = []
    if result.discontinued:
        places = sum(len(f.locations) for f in result.discontinued)
        found.append(
            f"{count(len(result.discontinued), 'discontinued code')} in {count(places, 'place')}"
        )
    if result.old_lists:
        found.append(count(len(result.old_lists), "old code list"))
    return f"Found {' and '.join(found)}."


def _old_list(old: OldList) -> str:
    gone = len(old.discontinued)
    return (
        f"{old.file}\n"
        f"  holds {old.codes:,} codes and looks closest to the list of {written(old.closest)}\n"
        f"  {count(gone, 'code')} in it {'is' if gone == 1 else 'are'} discontinued: "
        f"{shortened(old.discontinued)}"
    )


def _discontinued(finding: Finding[Discontinued], codebook: Codebook, day: date) -> str:
    old = finding.about
    verb = "is discontinued from" if old.since > date.today() else "was discontinued on"
    lines = [f"{dotted(old.code)}  {old.title}", f"  {verb} {written(old.since)}"]
    if old.replacements:
        lines.append("  replaced by")
        shown = old.replacements[:MOST_REPLACEMENTS]
        lines += [f"    {dotted(new):9} {codebook.title(new, day)}" for new in shown]
        lines += _more(len(old.replacements) - len(shown), "    ")
    else:
        lines.append("  the official tables name no replacement")
    return "\n".join([*lines, "  found in", *_places(finding)])


def _notes(result: Result, codebook: Codebook, day: date) -> list[str]:
    sections: list[tuple[str, list[Finding], Callable[[Finding], str]]] = [
        ("Discontinued in the next update", result.ending, _ending),
        ("Discontinued, but the replacement is in the same file", result.beside_replacement, _kept),
        ("New codes in a group you use", result.missing, _missing),
        ("Official wording has changed", result.reworded, _reworded),
    ]
    notes = []
    for heading, findings, describe in sections:
        if findings:
            lines = [heading]
            for finding in findings[:MOST_NOTES]:
                lines += [f"  {describe(finding)}", *_places(finding)]
            notes.append("\n".join([*lines, *_more(len(findings) - MOST_NOTES, "  ")]))
    return notes


def _ending(finding: Finding[Discontinued]) -> str:
    old = finding.about
    new = shortened(old.replacements)
    return f"{dotted(old.code)} stops on {written(old.since)}" + (f", use {new}" if new else "")


def _kept(finding: Finding[Discontinued]) -> str:
    return f"{dotted(finding.about.code)} stopped on {written(finding.about.since)}"


def _missing(finding: Finding[Added]) -> str:
    new = finding.about
    return f"{dotted(new.code)} {new.title}, added {written(new.since)}"


def _reworded(finding: Finding[Reworded]) -> str:
    changed = finding.about
    return f'{dotted(changed.code)} is now "{changed.new}", was "{changed.old}"'


def _places(finding: Finding) -> list[str]:
    shown = finding.locations[:MOST_PLACES]
    lines = [f"    {place.file}:{place.line}" for place in shown]
    return lines + _more(len(finding.locations) - len(shown), "    ")


def _more(extra: int, indent: str) -> list[str]:
    return [f"{indent}and {extra} more"] if extra > 0 else []
