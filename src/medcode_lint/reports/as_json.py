import json
from dataclasses import asdict
from datetime import date

from medcode_lint import __version__
from medcode_lint.codebook import Codebook, dotted
from medcode_lint.scan import Finding, Result


def render(result: Result, codebook: Codebook, day: date) -> str:
    report = {
        "version": __version__,
        "system": codebook.system,
        "edition": codebook.edition,
        "check_date": day.isoformat(),
        "newest_list": codebook.releases[-1].isoformat(),
        "files": result.files,
        "codes": result.codes,
        "discontinued": [_finding(f, codebook, day) for f in result.findings],
        "left_alone": [_finding(f, codebook, day) for f in result.kept],
        "unread": result.unread,
    }
    return json.dumps(report, indent=2, ensure_ascii=False) + "\n"


def _finding(finding: Finding, codebook: Codebook, day: date) -> dict:
    old = finding.code
    return {
        "code": dotted(old.code),
        "title": old.title,
        "since": old.since.isoformat(),
        "replacements": [
            {"code": dotted(new), "title": codebook.title(new, day)} for new in old.replacements
        ],
        "locations": [asdict(place) for place in finding.locations],
    }
