import json
from datetime import date
from pathlib import Path

import pytest

from medcode_lint.cli import CLEAN, FAILED, FOUND, main, next_release

CLINIC = str(Path(__file__).parent.parent / "examples/clinic")


def test_text(capsys):
    assert main(["scan", CLINIC, "--date", "2026-12-29"]) == FOUND
    output = capsys.readouterr().out
    assert "M54.5  Low back pain\n  was discontinued on 1 October 2021" in output
    assert "billing.js:4" in output
    assert "L30.8 stops on 1 April 2027, use L30.81, L30.89" in output
    assert "N18.3 stopped on 1 October 2020\n    kidney_report.sql:4" in output


def test_json(capsys):
    main(["scan", CLINIC, "--date", "2027-04-01", "--json"])
    report = json.loads(capsys.readouterr().out)
    assert [f["code"] for f in report["errors"]["discontinued"]] == ["L30.8", "M54.5"]
    assert report["errors"]["discontinued"][0]["replacements"][0]["code"] == "L30.81"
    assert report["notes"]["beside_replacement"][0]["code"] == "N18.3"


def test_notes_do_not_fail(tmp_path):
    (tmp_path / "a.py").write_text("icd = 'L30.8'")
    assert main(["scan", str(tmp_path), "--date", "2026-12-29"]) == CLEAN


def test_clean(tmp_path, capsys):
    assert main(["scan", str(tmp_path)]) == CLEAN
    assert "No discontinued codes found." in capsys.readouterr().out


@pytest.mark.parametrize("arguments", [["missing"], [".", "--settings", "missing.toml"]])
def test_failure(arguments, capsys):
    assert main(["scan", *arguments]) == FAILED
    assert capsys.readouterr().err.startswith("medcode-lint: ")


def test_says_when_the_lists_are_old(tmp_path, capsys):
    main(["scan", str(tmp_path), "--date", "2099-01-01"])
    assert "Update medcode-lint" in capsys.readouterr().err


def test_next_release():
    assert next_release(date(2026, 10, 1)) == date(2027, 4, 1)
    assert next_release(date(2027, 4, 1)) == date(2027, 10, 1)
