"""SARIF 2.1.0, the format GitHub code scanning and many editors read."""

import json
from urllib.parse import quote

from medcode_lint import __version__
from medcode_lint.reports.problems import RULES, Problem, problems
from medcode_lint.scan import Result

SCHEMA = "https://json.schemastore.org/sarif-2.1.0.json"


def render(result: Result, base: str) -> str:
    driver = {
        "name": "medcode-lint",
        "version": __version__,
        "rules": [
            {"id": rule, "shortDescription": {"text": title}} for rule, title in RULES.items()
        ],
    }
    results = [_result(problem, base) for problem in problems(result)]
    runs = [{"tool": {"driver": driver}, "columnKind": "unicodeCodePoints", "results": results}]
    report = {"$schema": SCHEMA, "version": "2.1.0", "runs": runs}
    return json.dumps(report, indent=2, ensure_ascii=False) + "\n"


def _result(problem: Problem, base: str) -> dict:
    place = problem.place
    return {
        "ruleId": problem.rule,
        "level": problem.level,
        "message": {"text": f"{problem.title}. {problem.message}"},
        "locations": [
            {
                "physicalLocation": {
                    "artifactLocation": {"uri": quote(base + place.file)},
                    "region": {"startLine": place.line, "startColumn": place.column},
                }
            }
        ],
    }
