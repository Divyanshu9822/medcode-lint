import pytest

from medcode_lint.finder import Place, find_codes


def test_finds_where(codebook):
    text = 'icd = [\n  "E11.9", "M54.5",\n  "M54.5",\n]'
    assert find_codes(text, codebook)["M545"] == [Place(2, 13), Place(3, 4)]


@pytest.mark.parametrize(
    "text",
    [
        "part M54.5 fits the pump",
        "version = 'M54.5'",
        "icd 10.M54.5.2",
        "icd LIKE 'M54.5%'",
        "icd M54.5.*",
        "icd M54.55555",
        "diagnosis Z99.9",
    ],
)
def test_ignores_what_is_not_a_code(codebook, text):
    assert "M545" not in find_codes(text, codebook)


def test_a_few_known_codes_are_enough(codebook):
    assert "M545" in find_codes("['M54.5', 'E11.9', 'J44.1']", codebook)


def test_codes_without_the_dot_need_a_real_list(codebook):
    codes = "M545 E119 J441 I509 K219 N179 F329 E785"
    assert "M545" in find_codes(codes, codebook)
    assert find_codes("M545 E119", codebook) == {}
    assert find_codes(codes + " A1234 B9999 C8888 D7777", codebook) == {}


def test_ignore_comment(codebook):
    assert "M545" not in find_codes("icd = 'M54.5'  # medcode-lint: ignore", codebook)
