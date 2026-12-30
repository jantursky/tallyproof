from datetime import date
from decimal import Decimal
from typing import Any

import pytest
from pydantic import ValidationError

from tallyproof import (
    Document,
    ExtractedField,
    Extraction,
    Pack,
    Period,
    Relation,
    Report,
    Status,
    verify,
)
from tallyproof.model import combine

PASS, FAIL, UNKNOWN = Status.PASS, Status.FAIL, Status.UNKNOWN
IBAN = "GB82 WEST 1234 5698 7654 32"


def amount(name: str, value: str, **extra: Any) -> ExtractedField:
    return ExtractedField(name=name, type="amount", value=value, **extra)


def run(pack: Pack, document: Document | None, *fields: ExtractedField, **extra: Any) -> Report:
    return verify(Extraction(country="XX", fields=fields, **extra), document, pack=pack)


def outcome(report: Report, check: str) -> list[tuple[Status, str]]:
    return [(r.status, r.reason) for r in report.results if r.check == check]


def test_combine_never_turns_nothing_into_pass() -> None:
    assert combine([]) is UNKNOWN
    assert combine([PASS, UNKNOWN]) is UNKNOWN
    assert combine([UNKNOWN, FAIL, PASS]) is FAIL
    assert combine([PASS, PASS]) is PASS


@pytest.mark.parametrize("value", [1.5, True, None])
def test_values_must_be_text_or_integer(value: object) -> None:
    with pytest.raises(ValidationError):
        ExtractedField.model_validate({"name": "a", "type": "amount", "value": value})


def test_tolerance_cannot_be_negative_or_infinite() -> None:
    for bad in ("-1", "Infinity", "NaN"):
        with pytest.raises(ValidationError):
            Extraction(country="XX", fields=(), tolerance=Decimal(bad))


def test_repeated_field_names_are_rejected(pack: Pack) -> None:
    with pytest.raises(ValueError, match="unique"):
        run(pack, None, amount("a", "1"), amount("a", "2"))


def test_empty_extraction_is_unknown(pack: Pack) -> None:
    assert run(pack, None).status is UNKNOWN


@pytest.mark.parametrize(
    ("kind", "value", "expected"),
    [
        ("iban", IBAN, (PASS, "checksum_ok")),
        ("iban", IBAN[:-1] + "3", (FAIL, "checksum_failed")),
        ("tax_id", "123", (UNKNOWN, "no_rule")),
    ],
)
def test_identifier(pack: Pack, kind: str, value: str, expected: tuple[Status, str]) -> None:
    item = ExtractedField(name="id", type=kind, value=value)
    report = run(pack, Document.from_text(value), item)
    assert outcome(report, "identifier") == [expected]
    assert outcome(report, "source") == [(PASS, "found")]


@pytest.mark.parametrize(
    ("value", "text", "expected"),
    [
        ("1234", "1 234", (PASS, "text_matches")),
        ("1243", "1 234", (FAIL, "text_differs")),
        ("1,5", "1,5", (FAIL, "not_canonical")),
        ("1234", "1.234", (UNKNOWN, "number_ambiguous")),
    ],
)
def test_format(pack: Pack, value: str, text: str, expected: tuple[Status, str]) -> None:
    report = run(pack, None, amount("a", value, text=text))
    assert outcome(report, "format") == [expected]


def test_date_format_without_printed_text_is_unknown(pack: Pack) -> None:
    item = ExtractedField(name="d", type="date", value="2025-12-31")
    assert outcome(run(pack, None, item), "format") == [(UNKNOWN, "no_printed_text")]


@pytest.mark.parametrize(
    ("source", "value", "expected"),
    [
        ("Total  1 234 567  9", "1234567", (PASS, "found")),
        ("Total  -12,50", "-12.5", (PASS, "found")),
        ("Total  12  345", "12345", (FAIL, "not_found")),
        ("Total  1 235", "1234", (FAIL, "not_found")),
        ("Total  1.234", "1234", (UNKNOWN, "number_ambiguous")),
        ("Total  (123)", "-123", (UNKNOWN, "number_ambiguous")),
        ("Total  123-", "-123", (UNKNOWN, "number_ambiguous")),
        ("", "1", (UNKNOWN, "unreadable_pages")),
        ("1", "x", (UNKNOWN, "not_canonical")),
    ],
)
def test_amount_source(pack: Pack, source: str, value: str, expected: tuple[Status, str]) -> None:
    report = run(pack, Document.from_text(source), amount("a", value))
    assert outcome(report, "source") == [expected]


def test_evidence_points_at_the_text(pack: Pack) -> None:
    document = Document.from_text("Cover", "Assets   1 234")
    report = run(pack, document, amount("a", "1234", page=2))
    (result,) = [r for r in report.results if r.check == "source"]
    (evidence,) = result.evidence
    assert (evidence.page, evidence.text) == (2, "1 234")
    assert evidence.box is not None
    assert document.pages[1].text[evidence.start : evidence.end] == "1 234"


def test_wrong_page_fails(pack: Pack) -> None:
    report = run(pack, Document.from_text("1", "2"), amount("a", "1", page=2))
    assert outcome(report, "source") == [(FAIL, "wrong_page")]


def test_without_document_nothing_passes(pack: Pack) -> None:
    report = run(pack, None, amount("a", "1"))
    assert outcome(report, "source") == [(UNKNOWN, "no_document")]
    assert report.status is UNKNOWN


@pytest.mark.parametrize(
    ("source", "value", "expected"),
    [
        ("Štúrova ulica", "Štúrova", (PASS, "found")),
        ("Name: Acme, s.r.o.", "Acme, s.r.o.", (PASS, "found")),
        ("Sturova ulica", "Štúrova", (FAIL, "diacritics_differ")),
        ("Кузня", "Кузня", (PASS, "found")),
        ("MAPKA", "МАРКА", (FAIL, "script_differs")),
        ("", "Acme", (UNKNOWN, "unreadable_pages")),
        ("Other", "Acme", (FAIL, "not_found")),
    ],
)
def test_text_source(pack: Pack, source: str, value: str, expected: tuple[Status, str]) -> None:
    item = ExtractedField(name="name", type="text", value=value)
    assert outcome(run(pack, Document.from_text(source), item), "source") == [expected]


def test_mixed_script_fails(pack: Pack) -> None:
    item = ExtractedField(name="name", type="text", value="Acmе")  # last letter is Cyrillic
    report = run(pack, Document.from_text("Acmе"), item)
    assert outcome(report, "script") == [(FAIL, "mixed_script")]
    assert report.fields[0].status is FAIL


BALANCE = "in thousands\nAssets  100\nLiabilities  60\nEquity  40"


def balance(assets: str) -> tuple[ExtractedField, ...]:
    return (
        amount("assets.current", assets),
        amount("liabilities.current", "60"),
        amount("equity.current", "40"),
    )


@pytest.mark.parametrize(
    ("assets", "tolerance", "expected"),
    [
        ("100", "0", (PASS, "sum_ok")),
        ("101", "1", (PASS, "sum_ok")),
        ("101", "0", (FAIL, "sum_differs")),
    ],
)
def test_balance(pack: Pack, assets: str, tolerance: str, expected: tuple[Status, str]) -> None:
    report = run(
        pack,
        None,
        *balance(assets),
        form="xx.balance",
        tolerance=Decimal(tolerance),
        period=Period(end=date(2025, 12, 31)),
    )
    assert outcome(report, "sum") == [expected]


def test_missing_row_is_unknown(pack: Pack) -> None:
    report = run(
        pack, None, *balance("100")[:2], form="xx.balance", period=Period(end=date(2025, 12, 31))
    )
    assert outcome(report, "sum") == [(UNKNOWN, "rows_missing")]


def test_relation_without_any_row_is_unknown(pack: Pack) -> None:
    report = run(
        pack,
        None,
        amount("other.current", "1"),
        form="xx.balance",
        period=Period(end=date(2025, 12, 31)),
    )
    assert outcome(report, "sum") == [(UNKNOWN, "rows_missing")]


@pytest.mark.parametrize(
    ("extra", "reason"),
    [
        ({}, "no_relations"),
        ({"form": "xx.other"}, "form_not_verified"),
        ({"form": "xx.balance"}, "form_validity"),
        ({"form": "xx.balance", "period": Period(end=date(2040, 1, 1))}, "form_validity"),
    ],
)
def test_sums_that_cannot_be_checked(pack: Pack, extra: dict[str, Any], reason: str) -> None:
    report = run(pack, None, *balance("100"), **extra)
    assert outcome(report, "form") == [(UNKNOWN, reason)]
    assert outcome(report, "sum") == []


@pytest.mark.parametrize(
    ("source", "declared", "expected", "multiplier"),
    [
        ("in thousands", None, (PASS, "unit_ok"), 1000),
        ("in thousands", 1, (FAIL, "unit_differs"), None),
        ("no unit here", 1000, (UNKNOWN, "unit_not_stated"), 1000),
        ("in thousands, in euros", None, (UNKNOWN, "unit_conflict"), None),
    ],
)
def test_unit(
    pack: Pack,
    source: str,
    declared: int | None,
    expected: tuple[Status, str],
    multiplier: int | None,
) -> None:
    report = run(pack, Document.from_text(source), amount("a", "1"), unit=declared)
    assert outcome(report, "unit") == [expected]
    assert report.unit == multiplier


@pytest.mark.parametrize(
    ("period", "expected"),
    [
        (
            Period(start=date(2025, 1, 1), end=date(2025, 12, 31), previous_end=date(2024, 12, 31)),
            (PASS, "period_order_ok"),
        ),
        (Period(end=date(2025, 12, 31), previous_end=date(2025, 12, 31)), (FAIL, "period_order")),
        (Period(start=date(2026, 1, 1), end=date(2025, 12, 31)), (FAIL, "period_order")),
        (
            Period(
                end=date(2025, 12, 31),
                previous_start=date(2024, 12, 31),
                previous_end=date(2024, 1, 1),
            ),
            (FAIL, "period_order"),
        ),
        (Period(end=date(2025, 12, 31)), (UNKNOWN, "no_previous_period")),
        (
            Period(start=date(2025, 1, 1), end=date(2025, 12, 31), previous_end=date(2023, 12, 31)),
            (UNKNOWN, "period_gap"),
        ),
    ],
)
def test_period(pack: Pack, period: Period, expected: tuple[Status, str]) -> None:
    report = run(pack, None, period=period)
    assert outcome(report, "period") == [expected]


def test_period_dates_are_looked_up_in_the_document(pack: Pack) -> None:
    period = Period(end=date(2025, 12, 31), previous_end=date(2024, 12, 31))
    report = run(pack, Document.from_text("as of 31. December 2025"), period=period)
    assert outcome(report, "source") == [(PASS, "found"), (FAIL, "not_found")]


def test_document_and_fields_all_pass(pack: Pack) -> None:
    both = [
        f.model_copy(update={"name": f.name.replace("current", column), "text": str(f.value)})
        for column in ("current", "previous")
        for f in balance("100")
    ]
    report = run(
        pack,
        Document.from_text(BALANCE + "\nas of 31.12.2025 and 31.12.2024"),
        *both,
        form="xx.balance",
        period=Period(end=date(2025, 12, 31), previous_end=date(2024, 12, 31)),
    )
    assert report.status is PASS, [r for r in report.results if r.status is not PASS]
    assert {f.status for f in report.fields} == {PASS}


def test_relation_limited_to_columns(pack: Pack) -> None:
    relation = Relation(total="a", plus=("b",), columns=("current",))
    report = run(
        pack,
        None,
        amount("a.gross", "5"),
        amount("a.current", "1"),
        amount("b.current", "1"),
        relations=(relation,),
    )
    assert outcome(report, "sum") == [(PASS, "sum_ok")]


@pytest.mark.parametrize(
    ("source", "value", "status"),
    [
        ("Loss  - 1 234", "1234", UNKNOWN),
        ("Loss  - 1 234", "-1234", UNKNOWN),
        ("Loss  −1 234", "-1234", PASS),
        ("Loss  −1 234", "234", FAIL),
        ("Loss  (1 234)", "-1234", UNKNOWN),
        ("Loss  1 234-", "-1234", UNKNOWN),
        ("Sum  €1 234", "234", UNKNOWN),
        ("Sum  €1 234", "1234", UNKNOWN),
        ("Sum  1 234,-", "1234", UNKNOWN),
        ("Sum  1 234 €", "1234", PASS),
        ("Sum  1,234", "1234", UNKNOWN),
        ("Sum  1,234.00", "1234", UNKNOWN),
        ("Sum  -", "0", UNKNOWN),
        ("Row 3 500", "500", UNKNOWN),
    ],
)
def test_signs_and_neighbours_are_never_guessed(
    pack: Pack, source: str, value: str, status: Status
) -> None:
    report = run(pack, Document.from_text(source), amount("a", value))
    assert [r.status for r in report.results if r.check == "source"] == [status]


@pytest.mark.parametrize(
    ("kind", "source", "value", "expected"),
    [
        ("iban", "IBAN:GB82 WEST 1234 5698 7654 32", IBAN, (PASS, "found")),
        ("company_id", "ID  9  9  9", "999", (PASS, "found")),
        ("text", "„Acme s.r.o.“, Brno", "Acme s.r.o.", (PASS, "found")),
        ("text", "Acme (SK), Brno", "Acme (SK)", (PASS, "found")),
        ("text", "Very Long\nName", "Long Name", (UNKNOWN, "partial_match")),
        ("text", "xAcme", "Acme", (UNKNOWN, "partial_match")),
        ("date", "31/12/2025", "2025-12-31", (UNKNOWN, "date_format")),
        ("date", "31.12.25", "2025-12-31", (UNKNOWN, "date_format")),
        ("date", "31 december 2025", "2025-12-31", (UNKNOWN, "date_format")),
        ("date", "1.1.2025", "2025-12-31", (FAIL, "not_found")),
        ("date", "31. ➊ 2025", "2025-12-31", (FAIL, "not_found")),
        ("date", "x", "2026-W01-3", (UNKNOWN, "not_canonical")),
    ],
)
def test_printed_variants(
    pack: Pack, kind: str, source: str, value: str, expected: tuple[Status, str]
) -> None:
    item = ExtractedField.model_validate({"name": "a", "type": kind, "value": value})
    assert outcome(run(pack, Document.from_text(source), item), "source") == [expected]


def test_page_filter_comes_before_evidence_limit(pack: Pack) -> None:
    document = Document.from_text("0  0  0  0  0  0", "0")
    report = run(pack, document, amount("a", "0", page=2))
    assert outcome(report, "source") == [(PASS, "found")]


def test_unclear_stated_page_is_not_wrong_page(pack: Pack) -> None:
    report = run(pack, Document.from_text("1234", "1.234"), amount("a", "1234", page=2))
    assert outcome(report, "source") == [(UNKNOWN, "page_unclear")]


@pytest.mark.parametrize("terms", [{}, {"plus": ("a",)}])
def test_meaningless_relations_are_rejected(terms: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        Relation(total="a", **terms)


@pytest.mark.parametrize("value", ["", " ", "-"])
def test_blank_values_are_rejected(value: str) -> None:
    with pytest.raises(ValidationError):
        ExtractedField(name="a", type="iban", value=value)


def test_huge_numbers_are_not_rounded_into_a_pass(pack: Pack) -> None:
    relation = Relation(total="a", plus=("b",))
    report = run(
        pack,
        None,
        amount("a.current", "1" + "0" * 70),
        amount("b.current", "1" + "0" * 69 + "1"),
        relations=(relation,),
    )
    assert outcome(report, "sum") == [(UNKNOWN, "too_long")]


def test_unknown_form_without_amounts_is_reported(pack: Pack) -> None:
    assert outcome(run(pack, None, form="xx.other"), "form") == [(UNKNOWN, "form_not_verified")]


def test_missing_previous_column_is_unknown(pack: Pack) -> None:
    period = Period(end=date(2025, 12, 31), previous_end=date(2024, 12, 31))
    report = run(pack, None, *balance("100"), form="xx.balance", period=period)
    assert outcome(report, "sum") == [(PASS, "sum_ok"), (UNKNOWN, "column_missing")]


def test_mixed_script_allows_hyphenated_names(pack: Pack) -> None:
    item = ExtractedField(name="n", type="text", value="ABC-Сервіс")
    assert outcome(run(pack, None, item), "script") == []
