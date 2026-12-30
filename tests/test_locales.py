import re
from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest

from tallyproof import Document, Pack
from tallyproof.locales import ParseError, month_table, parse_amount, parse_canonical, parse_date
from tallyproof.source import find_date
from tallyproof.text import strip_diacritics


@pytest.mark.parametrize(
    ("text", "value"),
    [
        ("1 234 567", "1234567"),
        ("1 234,50", "1234.50"),
        ("1\u00a0234", "1234"),
        ("−12,5", "-12.5"),
        ("1.234,00", "1234.00"),
        ("1.234.567", "1234567"),
        ("0", "0"),
    ],
)
def test_amount_valid(pack: Pack, text: str, value: str) -> None:
    assert parse_amount(text, pack.locale) == Decimal(value)


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        ("12 34", "number_format"),
        ("1,234.56", "number_format"),
        ("abc", "number_format"),
        ("", "number_format"),
        ("(100)", "number_format"),
        ("1.234", "number_ambiguous"),
    ],
)
def test_amount_not_guessed(pack: Pack, text: str, reason: str) -> None:
    with pytest.raises(ParseError) as error:
        parse_amount(text, pack.locale)
    assert error.value.reason == reason


@pytest.mark.parametrize("value", ["1 234", "1,5", "1e3", "NaN", ""])
def test_canonical_rejects(value: str) -> None:
    with pytest.raises(ParseError):
        parse_canonical(value)


@pytest.mark.parametrize("text", ["2025-12-31", "31.12.2025", "31. 12. 2025", "31. December 2025"])
def test_date_valid(pack: Pack, text: str) -> None:
    assert parse_date(text, pack.locale) == date(2025, 12, 31)


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        ("31. 2. 2025", "date_impossible"),
        ("31. Smarch 2025", "month_unknown"),
        ("12/31/2025", "date_format"),
    ],
)
def test_date_not_guessed(pack: Pack, text: str, reason: str) -> None:
    with pytest.raises(ParseError) as error:
        parse_date(text, pack.locale)
    assert error.value.reason == reason


def test_month_table_needs_twelve_names() -> None:
    with pytest.raises(ValueError, match="twelve"):
        month_table("january february")


def test_pack_can_add_a_date_order(pack: Pack) -> None:
    year_first = re.compile(r"(?P<y>\d{4})\. (?P<m>[^\W\d_]+) (?P<d>\d{1,2})\.?")
    locale = replace(pack.locale, date_patterns=(year_first,))
    assert parse_date("2025. December 31.", locale) == date(2025, 12, 31)
    document = Document.from_text("as of 2025. December 31.")
    assert [e.page for e in find_date(document, date(2025, 12, 31), locale)] == [1]
    assert find_date(document, date(2025, 12, 31), pack.locale) == []


def test_stroked_letters_count_as_diacritics() -> None:
    assert strip_diacritics("Łódź") == "Lodz"
