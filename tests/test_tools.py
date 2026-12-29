from datetime import date

import pytest

import build_codes
import find_new_lists


def line(code, billable, title):
    return f"00001 {code:7} {billable} {title:60} {title}"


def test_order_file():
    text = "\n".join([line("M54", 0, "Dorsalgia"), line("M545", 1, "Low back pain")])
    assert build_codes.parse_order_file(text) == {
        "M54": (0, "Dorsalgia"),
        "M545": (1, "Low back pain"),
    }


def test_history_keeps_only_changes():
    first = {"A": (1, "a"), "B": (1, "b")}
    second = {"A": (0, "a")}
    assert build_codes.history([first, first, second]) == {
        "A": [[0, 1, "a"], [2, 0, "a"]],
        "B": [[0, 1, "b"], [2, -1, ""]],
    }


def test_replacements():
    table = 'Current code assignment,Effective,Previous\nM54.50,2021,M54.5\nA1B.2,2020,"C10, D11.2"'
    assert build_codes.replacements([table]) == {
        "C10": ["A1B2"],
        "D112": ["A1B2"],
        "M545": ["M5450"],
    }


def test_stops_when_the_official_counts_differ():
    before, after = {"A": (1, "a")}, {"A": (0, "a"), "A1": (1, "a1"), "A2": (1, "a2")}
    build_codes.check_counts("2027", (2, 2, 1), [before], after)
    with pytest.raises(ValueError, match="official"):
        build_codes.check_counts("2027", (2, 3, 1), [before], after)


def test_finds_only_new_lists():
    page = """
      <a href="/files/zip/2027-code-descriptions-tabular-order.zip">
      <a href="/files/zip/2099-code-descriptions-tabular-order.zip">
      <a href="/files/zip/april-1-2099-code-descriptions-tabular-order.zip">
      <a href="/files/zip/2099-icd-10-pcs-order-file-long-abbreviated-titles.zip">
      <a href="/files/zip/2099-icd-10-pcs-conversion-table.zip">
      <a href="/files/zip/2099-conversion-table.zip">
    """
    found = find_new_lists.new_entries(page)
    assert [(url.rsplit("/", 1)[1][:12], starts) for url, starts in found] == [
        ("2099-code-de", date(2098, 10, 1)),
        ("april-1-2099", date(2099, 4, 1)),
        ("2099-convers", None),
    ]
