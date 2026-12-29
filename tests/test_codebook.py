from datetime import date

import pytest

from medcode_lint.codebook import dotted

TODAY = date(2026, 12, 29)


@pytest.mark.parametrize(
    ("code", "since", "replacements"),
    [
        ("M545", date(2021, 10, 1), ("M5450", "M5451", "M5459")),
        ("N183", date(2020, 10, 1), ("N1830", "N1831", "N1832")),
        ("D691", date(2026, 10, 1), ("D6911", "D6919")),
        ("I480", None, None),
        ("E11", None, None),
    ],
)
def test_discontinued(codebook, code, since, replacements):
    old = codebook.discontinued(code, TODAY)
    assert (old and old.since, old and old.replacements) == (since, replacements)


def test_depends_on_the_day(codebook):
    assert codebook.discontinued("M545", date(2021, 9, 30)) is None
    assert codebook.discontinued("M545", date(2021, 10, 1))


def test_knows_the_next_update(codebook):
    assert codebook.discontinued("L308", date(2027, 3, 31)) is None
    assert codebook.discontinued("L308", date(2027, 4, 1)).replacements == ("L3081", "L3089")


def test_replacements_are_all_current(codebook):
    for code in ("N803", "I712", "E8881", "T814XXA"):
        replacements = codebook.discontinued(code, TODAY).replacements
        assert replacements
        assert all(codebook.is_current(new, TODAY) for new in replacements)


def test_a_code_without_a_replacement(codebook):
    assert codebook.discontinued("H8142", TODAY).replacements == ()


def test_before_the_first_list(codebook):
    with pytest.raises(ValueError, match="too early"):
        codebook.discontinued("M545", date(2015, 9, 30))


def test_next_update(codebook):
    ending = codebook.ending("L308", TODAY)
    assert (ending.since, ending.replacements) == (date(2027, 4, 1), ("L3081", "L3089"))
    assert codebook.ending("E119", TODAY) is None
    assert codebook.ending("M545", TODAY) is None


def test_new_codes_in_a_group(codebook):
    before = {c for c in codebook.codes(date(2020, 10, 1)) if c.startswith("F32")}
    assert [new.code for new in codebook.added_to_group(before, TODAY)] == ["F32A"]
    assert codebook.added_to_group(before, date(2021, 9, 30)) == []
    assert codebook.added_to_group(before - {"F320"}, TODAY) == []


def test_rewordings_skip_punctuation(codebook):
    assert codebook.rewordings("Z6841", TODAY) == []
    assert "Irritable bowel syndrome without diarrhea" in [
        changed.old for changed in codebook.rewordings("K589", TODAY)
    ]


@pytest.mark.parametrize("number", range(3, 18))
def test_dates_a_whole_list(codebook, number):
    day = codebook.releases[number]
    closest = codebook.closest_release(codebook.codes(day), date(2027, 4, 1))
    assert codebook.codes(closest) == codebook.codes(day)


def test_dates_part_of_a_list(codebook):
    part = {c for c in codebook.codes(date(2021, 10, 1)) if c[0] in "CDEFI"}
    closest = codebook.closest_release(part, TODAY)
    assert date(2021, 1, 1) <= closest <= date(2022, 4, 1)


def test_dotted():
    assert [dotted("I10"), dotted("M545"), dotted("S72001A")] == ["I10", "M54.5", "S72.001A"]
