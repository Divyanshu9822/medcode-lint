import os
from datetime import date

import pytest

from medcode_lint.scan import Location, scan
from medcode_lint.settings import Settings

ON = Settings(check_date=date(2026, 12, 29))
OLD = "icd = 'M54.5'"


def codes(findings):
    return [f.about.code for f in findings]


def test_groups_places_by_code(project, codebook):
    root = project(a_dot_py=OLD, lib__b_dot_py=f"\n{OLD}")
    [finding] = scan(root, ON, codebook).discontinued
    assert finding.locations == (Location("a.py", 1, 8), Location("lib/b.py", 2, 8))


def test_leaves_a_list_with_old_and_new_codes_alone(project, codebook):
    result = scan(project(a_dot_py="icd = 'N18.3 N18.30 M54.5'"), ON, codebook)
    assert codes(result.discontinued) == ["M545"]
    assert codes(result.beside_replacement) == ["N183"]


def test_skips_tests_and_dependencies(project, codebook):
    root = project(
        tests__a_dot_py=OLD,
        node_modules__b_dot_js=OLD,
        test_c_dot_py=OLD,
        d_dot_spec_dot_ts=OLD,
        latest_dot_py=OLD,
    )
    files = [p.file for f in scan(root, ON, codebook).discontinued for p in f.locations]
    assert files == ["latest.py"]


def test_skip_and_ignore_settings(project, codebook):
    root = project(data__old__a_dot_csv="icd\nM54.5", data__b_dot_csv="icd\nK21.0", c_dot_sql=OLD)
    settings = Settings(check_date=ON.check_date, skip=("data/old/",), ignore_codes=("K21.0",))
    [finding] = scan(root, settings, codebook).discontinued
    assert [p.file for p in finding.locations] == ["c.sql"]


def test_can_include_tests(project, codebook):
    settings = Settings(check_date=ON.check_date, skip_tests=False)
    assert scan(project(tests__a_dot_py=OLD), settings, codebook).discontinued


def test_one_file(project, codebook):
    root = project(a_dot_py=OLD)
    assert scan(root / "a.py", ON, codebook).discontinued[0].locations[0].file == "a.py"


def test_notes(project, codebook):
    root = project(
        a_dot_sql="""
        ('F32.0', 'Mild'), ('F32.1', 'Moderate'), ('F32.2', 'Severe'), ('F32.3', 'Psychotic'),
        ('F32.4', 'Partial'), ('F32.5', 'Full'), ('F32.9', 'Unspecified'),
        ('F32.81', 'Premenstrual'), ('F32.89', 'Other'),
        ('K58.9', 'Irritable bowel syndrome without diarrhea'),
        ('L30.8', 'Other specified dermatitis')
        """
    )
    result = scan(root, ON, codebook)
    assert not result.has_errors
    assert codes(result.missing) == ["F32A"]
    assert codes(result.reworded) == ["K589"]
    assert codes(result.ending) == ["L308"]


def test_an_old_list_is_one_finding(project, codebook):
    old = "\n".join(sorted(codebook.codes(date(2021, 10, 1)))[:5000])
    result = scan(project(codes_dot_csv=old), ON, codebook)
    [found] = result.old_lists
    assert (found.file, found.codes) == ("codes.csv", 5000)
    assert "B373" in found.discontinued
    assert result.discontinued == result.missing == []


def test_a_current_list_is_fine(project, codebook):
    now = codebook.codes(ON.check_date)
    text = "\n".join(sorted(now))
    table = "\n".join(sorted({code[:6] for code in now}))
    assert not scan(project(a_dot_csv=text, b_dot_csv=table), ON, codebook).has_errors


@pytest.mark.parametrize("encoding", ["utf-16", "utf-8-sig", "latin-1"])
def test_encodings(tmp_path, codebook, encoding):
    (tmp_path / "a.csv").write_text("icd\nM54.5\nE11.9\n", encoding=encoding)
    [found] = scan(tmp_path, ON, codebook).discontinued
    assert found.locations[0].line == 2


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="needs named pipes")
def test_skips_files_that_never_end(tmp_path, codebook):
    os.mkfifo(tmp_path / "pipe.py")
    assert scan(tmp_path, ON, codebook).files == 0
