from datetime import date

from medcode_lint.scan import Location, scan
from medcode_lint.settings import Settings

ON = Settings(check_date=date(2026, 12, 29))
OLD = "icd = 'M54.5'"


def codes(findings):
    return [f.code.code for f in findings]


def test_groups_places_by_code(project, codebook):
    root = project(a_dot_py=OLD, lib__b_dot_py=f"\n{OLD}")
    [finding] = scan(root, ON, codebook).findings
    assert finding.locations == (Location("a.py", 1, 8), Location("lib/b.py", 2, 8))


def test_leaves_a_list_with_old_and_new_codes_alone(project, codebook):
    result = scan(project(a_dot_py="icd = 'N18.3 N18.30 M54.5'"), ON, codebook)
    assert codes(result.findings) == ["M545"]
    assert codes(result.kept) == ["N183"]


def test_skips_tests_and_dependencies(project, codebook):
    root = project(
        tests__a_dot_py=OLD,
        node_modules__b_dot_js=OLD,
        test_c_dot_py=OLD,
        d_dot_spec_dot_ts=OLD,
        latest_dot_py=OLD,
    )
    files = [p.file for f in scan(root, ON, codebook).findings for p in f.locations]
    assert files == ["latest.py"]


def test_skip_and_ignore_settings(project, codebook):
    root = project(data__old__a_dot_csv="icd\nM54.5", data__b_dot_csv="icd\nK21.0", c_dot_sql=OLD)
    settings = Settings(check_date=ON.check_date, skip=("data/old/",), ignore_codes=("K21.0",))
    [finding] = scan(root, settings, codebook).findings
    assert [p.file for p in finding.locations] == ["c.sql"]


def test_can_include_tests(project, codebook):
    settings = Settings(check_date=ON.check_date, skip_tests=False)
    assert scan(project(tests__a_dot_py=OLD), settings, codebook).findings


def test_one_file(project, codebook):
    root = project(a_dot_py=OLD)
    assert scan(root / "a.py", ON, codebook).findings[0].locations[0].file == "a.py"
