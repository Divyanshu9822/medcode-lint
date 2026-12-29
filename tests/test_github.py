import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from medcode_lint.cli import CLEAN, FAILED, FOUND, main
from medcode_lint.reports import as_github, as_sarif

ROOT = Path(__file__).parent.parent
SCAN = ["scan", "examples/clinic", "--date", "2026-12-29"]


def test_marks_lines(monkeypatch, tmp_path, capsys):
    summary = tmp_path / "summary.md"
    monkeypatch.chdir(ROOT)
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    assert main([*SCAN, "--github"]) == FOUND
    output = capsys.readouterr().out
    assert "::error file=examples/clinic/billing.js,line=4,col=" in output
    assert "title=M54.5 is discontinued::Low back pain. Discontinued from 1 October" in output
    assert "::notice file=examples/clinic/kidney_report.sql,line=4," in output
    assert "M54.5  Low back pain" in summary.read_text()


def test_file_names_cannot_give_commands(tmp_path, capsys):
    folder = tmp_path / "a,b%"
    folder.mkdir()
    (folder / "x.py").write_text("icd = 'M54.5'")
    main(["scan", str(tmp_path), "--github"])
    first, *_, end, mark = capsys.readouterr().out.strip().split("\n")
    assert first.removeprefix("::stop-commands::") == end.strip(":")
    assert "a%2Cb%25/x.py,line=1" in mark


def test_marks_are_limited(tmp_path, capsys):
    (tmp_path / "x.py").write_text("icd = 'M54.5'\n" * 30)
    main(["scan", str(tmp_path), "--github"])
    assert capsys.readouterr().out.count("\n::error ") == as_github.MOST_MARKS


def test_failure_is_marked(capsys):
    assert main(["scan", "missing", "--github"]) == FAILED
    assert capsys.readouterr().err.startswith("::error::medcode-lint: ")


def test_sarif(monkeypatch, tmp_path, capsys):
    report = tmp_path / "out.sarif"
    monkeypatch.chdir(ROOT)
    assert main([*SCAN, "--sarif", str(report)]) == FOUND
    [run] = json.loads(report.read_text())["runs"]
    rules = {rule["id"] for rule in run["tool"]["driver"]["rules"]}
    assert {r["ruleId"] for r in run["results"]} <= rules
    first = run["results"][0]
    place = first["locations"][0]["physicalLocation"]
    assert (first["ruleId"], first["level"]) == ("discontinued-code", "error")
    assert place["artifactLocation"]["uri"] == "examples/clinic/billing.js"
    assert place["region"]["startLine"] == 4


def test_sarif_is_limited(tmp_path):
    (tmp_path / "x.py").write_text("icd = 'M54.5'\n" * (as_sarif.MOST_RESULTS + 1))
    report = tmp_path / "out.sarif"
    main(["scan", str(tmp_path), "--sarif", str(report)])
    results = json.loads(report.read_text(encoding="utf-8"))["runs"][0]["results"]
    assert len(results) == as_sarif.MOST_RESULTS


def test_odd_file_names(tmp_path):
    folder = os.fsencode(tmp_path)
    try:
        for name in (b"caf\xff.py", "\u75c5\u540d.py".encode()):
            with open(os.path.join(folder, name), "w") as file:
                file.write("icd = 'M54.5'")
    except (OSError, UnicodeDecodeError):
        pytest.skip("this system does not allow such names")
    summary, report = tmp_path / "summary.md", tmp_path / "out.sarif"
    command = [sys.executable, "-m", "medcode_lint.cli", "scan", str(tmp_path), "--github"]
    done = subprocess.run(
        [*command, "--sarif", str(report)],
        env={**os.environ, "GITHUB_STEP_SUMMARY": str(summary), "PYTHONIOENCODING": "ascii"},
        capture_output=True,
    )
    assert done.returncode == FOUND, done.stderr
    assert done.stdout.count(b"\n::error ") == 2


def test_sarif_without_findings(tmp_path):
    report = tmp_path / "out.sarif"
    assert main(["scan", str(tmp_path), "--sarif", str(report)]) == CLEAN
    assert json.loads(report.read_text())["runs"][0]["results"] == []
