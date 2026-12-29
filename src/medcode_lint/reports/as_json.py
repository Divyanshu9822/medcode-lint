import json
from dataclasses import asdict
from datetime import date

from medcode_lint import __version__
from medcode_lint.codebook import Added, Codebook, Discontinued, Reworded, dotted
from medcode_lint.scan import Finding, OldList, Result


def render(result: Result, codebook: Codebook, day: date) -> str:
    def described(finding: Finding[Discontinued]) -> dict:
        return _discontinued(finding, codebook, day)

    report = {
        "version": __version__,
        "system": codebook.system,
        "edition": codebook.edition,
        "check_date": day.isoformat(),
        "newest_list": codebook.releases[-1].isoformat(),
        "files": result.files,
        "codes": result.codes,
        "errors": {
            "discontinued": [described(f) for f in result.discontinued],
            "old_lists": [_old_list(old) for old in result.old_lists],
        },
        "notes": {
            "ending": [described(f) for f in result.ending],
            "beside_replacement": [described(f) for f in result.beside_replacement],
            "missing": [_missing(f) for f in result.missing],
            "reworded": [_reworded(f) for f in result.reworded],
        },
        "unread": result.unread,
    }
    return json.dumps(report, indent=2, ensure_ascii=False) + "\n"


def _discontinued(finding: Finding[Discontinued], codebook: Codebook, day: date) -> dict:
    old = finding.about
    on = max(day, old.since)
    return {
        "code": dotted(old.code),
        "title": old.title,
        "since": old.since.isoformat(),
        "replacements": [
            {"code": dotted(new), "title": codebook.title(new, on)} for new in old.replacements
        ],
        "locations": _locations(finding),
    }


def _old_list(old: OldList) -> dict:
    return {
        "file": old.file,
        "codes": old.codes,
        "closest_list": old.closest.isoformat(),
        "discontinued": [dotted(code) for code in old.discontinued],
    }


def _missing(finding: Finding[Added]) -> dict:
    new = finding.about
    return {
        "code": dotted(new.code),
        "title": new.title,
        "since": new.since.isoformat(),
        "locations": _locations(finding),
    }


def _reworded(finding: Finding[Reworded]) -> dict:
    changed = finding.about
    return {
        "code": dotted(changed.code),
        "old": changed.old,
        "new": changed.new,
        "locations": _locations(finding),
    }


def _locations(finding: Finding) -> list[dict]:
    return [asdict(place) for place in finding.locations]
