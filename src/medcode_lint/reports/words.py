from collections.abc import Sequence
from datetime import date

from medcode_lint.codebook import dotted


def written(day: date) -> str:
    return f"{day.day} {day:%B %Y}"


def count(number: int, noun: str) -> str:
    return f"{number:,} {noun}{'' if number == 1 else 's'}"


def shortened(codes: Sequence[str], most: int = 6) -> str:
    extra = len(codes) - most
    return ", ".join(map(dotted, codes[:most])) + (f" and {extra} more" if extra > 0 else "")
