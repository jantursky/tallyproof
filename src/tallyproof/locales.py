"""Language neutral parsing of numbers and dates, driven by a pack's locale."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from .text import normalize


@dataclass(frozen=True)
class Locale:
    decimal: str
    groups: tuple[str, ...]
    """Separators of thousands that are unambiguous in this locale."""
    months: Mapping[str, int]
    """Every accepted form of every month name, lower case."""
    ambiguous_groups: tuple[str, ...] = ()
    """Separators that also appear in other conventions, such as ``.`` in ``1.234``."""
    date_patterns: tuple[re.Pattern[str], ...] = ()
    """Further date orders, with named groups ``y``, ``m`` (number or name) and ``d``."""
    day_first: bool = True
    """False where the year comes first, so that ``10. 01. 2025`` is not read as a date."""


class ParseError(ValueError):
    """The text cannot be read with certainty."""

    def __init__(self, reason: str, message: str) -> None:
        super().__init__(message)
        self.reason = reason


_CANONICAL = re.compile(r"-?[0-9]+(\.[0-9]+)?")


_MAX_DIGITS = 30


def parse_iso(text: str) -> date:
    """``YYYY-MM-DD`` only."""
    match = _ISO.fullmatch(text)
    if match:
        try:
            return date(int(match["y"]), int(match["m"]), int(match["d"]))
        except ValueError:
            pass
    raise ParseError("not_canonical", f"{text!r} is not a date such as 2025-12-31")


def parse_canonical(value: str | int) -> Decimal:
    text = str(value)
    if len(text) > _MAX_DIGITS:
        raise ParseError("too_long", f"a number of more than {_MAX_DIGITS} characters")
    if not _CANONICAL.fullmatch(text):
        raise ParseError("not_canonical", f"{text!r} is not a canonical number such as -1234.56")
    return Decimal(text)


def parse_amount(text: str, locale: Locale) -> Decimal:
    """Read an amount as printed. Raises :class:`ParseError` instead of guessing."""
    raw = normalize(text)
    sign = ""
    if raw.startswith("-"):
        sign, raw = "-", raw[1:].strip()
    whole, mark, fraction = raw.partition(locale.decimal)
    if mark and not re.fullmatch(r"[0-9]+", fraction):
        raise ParseError("number_format", f"{text!r} is not a number in this locale")
    for group in (*locale.groups, *locale.ambiguous_groups):
        if group not in whole:
            continue
        if not re.fullmatch(rf"[0-9]{{1,3}}({re.escape(group)}[0-9]{{3}})+", whole):
            raise ParseError("number_format", f"{text!r} has misplaced separators")
        if group in locale.ambiguous_groups and not mark and whole.count(group) == 1:
            raise ParseError("number_ambiguous", f"{text!r} can be read in two ways")
        whole = whole.replace(group, "")
        break
    if not re.fullmatch(r"[0-9]+", whole):
        raise ParseError("number_format", f"{text!r} is not a number in this locale")
    return Decimal(f"{sign}{whole}.{fraction}" if mark else f"{sign}{whole}")


_ISO = re.compile(r"(?P<y>\d{4})-(?P<m>\d{2})-(?P<d>\d{2})")
_NUMERIC = re.compile(r"(?P<d>\d{1,2})\. ?(?P<m>\d{1,2})\. ?(?P<y>\d{4})")
_NAMED = re.compile(r"(?P<d>\d{1,2})\. ?(?P<m>[^\W\d_]+) (?P<y>\d{4})")


def parse_date(text: str, locale: Locale) -> date:
    raw = normalize(text)
    day_first = (_NUMERIC, _NAMED) if locale.day_first else ()
    patterns = (_ISO, *day_first, *locale.date_patterns)
    match = next((m for p in patterns if (m := p.fullmatch(raw))), None)
    if match is None:
        raise ParseError("date_format", f"{text!r} is not a supported date format")
    month_text = match["m"].lower()
    month = int(month_text) if month_text.isdecimal() else locale.months.get(month_text)
    if month is None:
        raise ParseError("month_unknown", f"{match['m']!r} is not a known month name")
    try:
        return date(int(match["y"]), month, int(match["d"]))
    except ValueError:
        raise ParseError("date_impossible", f"{text!r} is not a calendar date") from None


DATE_PATTERN = re.compile(
    r"(?<![\w.])(\d{4}-\d{2}-\d{2}|\d{1,2}\. ?(?:\d{1,2}\.|[^\W\d_]+) ?\d{4})(?!(?![rр]\.)\w)"
)
"""Candidate day-first and ISO dates inside a line of text."""
ISO_PATTERN = re.compile(r"(?<![\w.])\d{4}-\d{2}-\d{2}(?!\w)")


def month_table(*forms: str) -> dict[str, int]:
    """Build a month table from whitespace separated lists of twelve names."""
    table: dict[str, int] = {}
    for names in forms:
        words = names.split()
        if len(words) != 12:
            raise ValueError("a month list needs twelve names")
        table.update({word.lower(): number for number, word in enumerate(words, start=1)})
    return table
