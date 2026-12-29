from datetime import date

from medcode_lint.codebook import Codebook, dotted
from medcode_lint.scan import Finding, Result

MOST_PLACES = 5
MOST_REPLACEMENTS = 6


def render(result: Result, codebook: Codebook, day: date) -> str:
    parts = [f"Checked {_count(result.codes, 'code')} in {_count(result.files, 'file')}."]
    parts += [_finding(finding, codebook, day) for finding in result.findings]
    if result.findings:
        places = sum(len(f.locations) for f in result.findings)
        found = _count(len(result.findings), "discontinued code")
        parts.append(f"{found} in {_count(places, 'place')}.")
    else:
        parts.append("No discontinued codes found.")
    if result.kept:
        codes = ", ".join(dotted(f.code.code) for f in result.kept)
        parts.append(f"Left alone because the replacement is in the same file: {codes}.")
    if result.unread:
        parts.append(f"Could not read: {', '.join(result.unread)}.")
    return "\n\n".join(parts)


def _finding(finding: Finding, codebook: Codebook, day: date) -> str:
    old = finding.code
    verb = "is discontinued from" if old.since > date.today() else "was discontinued on"
    lines = [f"{dotted(old.code)}  {old.title}", f"  {verb} {_day(old.since)}"]
    if old.replacements:
        lines.append("  replaced by")
        shown = old.replacements[:MOST_REPLACEMENTS]
        lines += [f"    {dotted(new):9} {codebook.title(new, day)}" for new in shown]
        lines += _more(len(old.replacements) - len(shown), "    ")
    else:
        lines.append("  the official tables name no replacement")
    lines.append("  found in")
    places = finding.locations[:MOST_PLACES]
    lines += [f"    {p.file}:{p.line}" for p in places]
    lines += _more(len(finding.locations) - len(places), "    ")
    return "\n".join(lines)


def _more(count: int, indent: str) -> list[str]:
    return [f"{indent}and {count} more"] if count > 0 else []


def _day(day: date) -> str:
    return f"{day.day} {day:%B %Y}"


def _count(number: int, noun: str) -> str:
    return f"{number:,} {noun}{'' if number == 1 else 's'}"
