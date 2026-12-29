from datetime import date

import pytest

from medcode_lint.settings import FILE_NAME, Settings, find_settings


def test_defaults(tmp_path):
    settings = find_settings(tmp_path)
    assert settings == Settings()
    assert settings.day == date.today()


def test_reads_the_file(tmp_path):
    (tmp_path / FILE_NAME).write_text(
        'edition = "US"\ncheck_date = 2027-04-01\nskip = ["data"]\nignore_codes = ["m54.5"]\n'
    )
    settings = find_settings(tmp_path)
    assert (settings.day, settings.skip) == (date(2027, 4, 1), ("data",))
    assert settings.ignored == {"M545"}


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ('edition = "UK"', "not supported"),
        ("skpi = []", "unknown setting skpi"),
        ('skip = "data"', "must be a list"),
        ('check_date = "soon"', "check_date"),
        ('skip_tests = "no"', "skip_tests"),
        ("skip = [", FILE_NAME),
    ],
)
def test_explains_mistakes(tmp_path, text, message):
    (tmp_path / FILE_NAME).write_text(text)
    with pytest.raises(ValueError, match=message):
        find_settings(tmp_path)
