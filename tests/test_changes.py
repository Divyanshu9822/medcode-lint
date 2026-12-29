import subprocess
from datetime import date

import pytest

from medcode_lint.changes import changed_lines, parse
from medcode_lint.scan import scan
from medcode_lint.settings import Settings

ON = Settings(check_date=date(2026, 12, 29))


@pytest.fixture
def git(tmp_path):
    def run(*arguments):
        who = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
        subprocess.run(["git", *who, *arguments], cwd=tmp_path, check=True, capture_output=True)

    run("init", "-q", "-b", "main")
    return run


def test_only_new_lines(git, project, codebook):
    root = project(a_dot_py="icd = 'M54.5'\n", old_dot_py="icd = 'I48.1'\n")
    git("add", ".")
    git("commit", "-qm", "one")
    git("switch", "-qc", "feature")
    git("mv", "old.py", "moved.py")
    project(a_dot_py="icd = 'M54.5'\nicd = 'N18.3'\n", app__my_file_dot_py="icd = 'K21.0'\n")
    git("add", ".")
    git("commit", "-qm", "two")

    assert changed_lines(root, "main") == {"a.py": {2}, "app/my_file.py": {1}}
    result = scan(root, ON, codebook, changed_lines(root, "main"))
    assert [f.about.code for f in result.discontinued] == ["K210", "N183"]
    assert changed_lines(root / "app", "main") == {"my_file.py": {1}}


def test_ignores_what_the_target_branch_added(git, project):
    root = project(a_dot_py="x\n")
    git("add", ".")
    git("commit", "-qm", "one")
    git("branch", "feature")
    project(b_dot_py="icd = 'M54.5'\n")
    git("add", ".")
    git("commit", "-qm", "two")
    git("switch", "-q", "feature")
    assert changed_lines(root, "main") == {}


def test_old_list_counts_only_new_codes(project, codebook):
    codes = sorted(codebook.codes(date(2021, 10, 1)))[:5000]
    root = project(codes_dot_csv="\n".join(codes))
    current = codes.index("E119") + 1
    gone = codes.index("B373") + 1
    assert not scan(root, ON, codebook, {"codes.csv": {current}}).has_errors
    [old] = scan(root, ON, codebook, {"codes.csv": {current, gone}}).old_lists
    assert old.discontinued == ("B373",)
    assert old.place.line == gone


def test_reads_awkward_diffs():
    diff = (
        "diff --git a/my file.sql b/my file.sql\n--- a/my file.sql\t\n+++ b/my file.sql\t\n"
        "@@ -0,0 +4,2 @@\n+++ b/fake.sql\n+x\n@@ -9 +12,0 @@ end\n-y\n"
        'diff --git "a/q\\"t.py" "b/q\\"t.py"\n--- "a/q\\"t.py"\n+++ "b/q\\"t.py"\n'
        "@@ -1 +1 @@\n+z\n"
    )
    assert parse(diff) == {"my file.sql": {4, 5}, 'q"t.py': {1}}


def test_unknown_commit(git, project):
    with pytest.raises(ValueError, match="could not compare with git"):
        changed_lines(project(a_dot_py="x"), "nope")
