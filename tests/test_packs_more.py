"""Poland, Germany, Hungary and Ukraine. All names and numbers are invented."""

from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from stdnum.iso7064 import mod_11_10

from tallyproof import Document, Extraction, Report, Status, load_pack, verify
from tallyproof.locales import ParseError, parse_amount, parse_date

PASS, FAIL, UNKNOWN = Status.PASS, Status.FAIL, Status.UNKNOWN
FONT = Path(__file__).parent / "fonts" / "DejaVuSans.ttf"
# An invented IdNr: ten digits plus the ISO 7064 mod 11,10 check digit.
IDNR = "8609574271" + mod_11_10.calc_check_digit("8609574271")


def check(country: str, fields: list[dict[str, Any]], **extra: Any) -> Report:
    document = extra.pop("document", None)
    data = {"country": country, "fields": fields, **extra}
    return verify(Extraction.model_validate(data), document)


@pytest.mark.parametrize(
    ("country", "kind", "value", "expected"),
    [
        ("PL", "tax_id", "9999999999", UNKNOWN),
        ("PL", "tax_id", "0999999999", FAIL),
        ("PL", "vat_id", "PL9999999999", UNKNOWN),
        ("PL", "vat_id", "PL999", FAIL),
        ("PL", "company_id", "999999999", UNKNOWN),
        ("PL", "company_id", "9999999999", UNKNOWN),
        ("PL", "company_id", "9999999", FAIL),
        ("DE", "tax_id", IDNR, PASS),
        ("DE", "tax_id", "99/999/99999", UNKNOWN),
        ("DE", "vat_id", "DE999999999", UNKNOWN),
        ("DE", "vat_id", "DE99", FAIL),
        ("DE", "company_id", "HRB 99999", UNKNOWN),
        # 9,7,3,1 weights over 9999999 give 351, so the check digit is 9.
        ("HU", "tax_id", "99999999-2-41", PASS),
        ("HU", "tax_id", "99999998-2-41", FAIL),
        ("HU", "tax_id", "00000000-2-41", UNKNOWN),
        ("HU", "tax_id", "999", FAIL),
        ("HU", "vat_id", "HU99999999", PASS),
        ("HU", "vat_id", "HU99999998", FAIL),
        ("HU", "vat_id", "99999999", FAIL),
        ("HU", "company_id", "01-09-999999", UNKNOWN),
        ("HU", "company_id", "99-09-999999", FAIL),
        ("UA", "company_id", "99999999", UNKNOWN),
        ("UA", "company_id", "999", FAIL),
        ("UA", "tax_id", "9999999999", UNKNOWN),
        ("UA", "tax_id", "99999999", UNKNOWN),
        ("UA", "tax_id", "9", FAIL),
        ("UA", "vat_id", "999999999999", UNKNOWN),
    ],
)
def test_identifiers(country: str, kind: str, value: str, expected: Status) -> None:
    report = check(country, [{"name": "id", "type": kind, "value": value}])
    assert [r.status for r in report.results if r.check == "identifier"] == [expected]


@pytest.mark.parametrize(
    ("country", "texts"),
    [
        ("PL", ["31 grudzień 2025", "31 grudnia 2025 r.", "31 grudniu 2025", "31.12.2025"]),
        ("DE", ["31. Dezember 2025", "31.12.2025"]),
        (
            "HU",
            [
                "2025. december 31.",
                "2025. dec. 31-én",
                "2025. 12. 31.",
                "2025 December 31-ig",
                "2025. december 31-i",
            ],
        ),
        ("UA", ["31 грудня 2025 року", "31 грудень 2025", "31 грудні 2025 р.", "31.12.2025"]),
    ],
)
def test_dates(country: str, texts: list[str]) -> None:
    locale = load_pack(country).locale
    assert set(locale.months.values()) == set(range(1, 13))
    for text in texts:
        assert parse_date(text, locale) == date(2025, 12, 31), text
    with pytest.raises(ParseError):
        parse_date("31 Smarch 2025", locale)
    with pytest.raises(ParseError):
        parse_date("12/31/2025", locale)


def test_austrian_month_names() -> None:
    locale = load_pack("DE").locale
    assert parse_date("1. Jänner 2025", locale) == date(2025, 1, 1)
    assert parse_date("1. Feber 2025", locale) == date(2025, 2, 1)


@pytest.mark.parametrize(
    ("country", "text", "value"),
    [
        ("DE", "1.234", "1234"),
        ("DE", "1.234.567,89", "1234567.89"),
        ("PL", "1 234,50", "1234.50"),
        ("HU", "12 345", "12345"),
        ("UA", "1 234,5", "1234.5"),
    ],
)
def test_amounts(country: str, text: str, value: str) -> None:
    assert parse_amount(text, load_pack(country).locale) == Decimal(value)


@pytest.mark.parametrize("country", ["PL", "HU", "UA"])
def test_single_dot_stays_ambiguous(country: str) -> None:
    with pytest.raises(ParseError, match="two ways"):
        parse_amount("1.234", load_pack(country).locale)


@pytest.mark.parametrize(
    ("country", "text", "unit"),
    [
        ("PL", "dane w tys. zł", 1000),
        ("PL", "w tysiącach złotych", 1000),
        ("PL", "w złotych", 1),
        ("PL", "w tys. sztuk", None),
        ("DE", "Angaben in TEUR", 1000),
        ("DE", "in Tausend Euro", 1000),
        ("DE", "Beträge in EUR", 1),
        ("DE", "Tausend Stück", None),
        ("HU", "adatok ezer forintban", 1000),
        ("HU", "adatok E Ft-ban", 1000),
        ("HU", "millió Ft", 1000000),
        ("HU", "ezer darab", None),
        ("UA", "Одиниця виміру: тис. грн", 1000),
        ("UA", "тис. шт", None),
    ],
)
def test_units(country: str, text: str, unit: int | None) -> None:
    field = {"name": "a", "type": "amount", "value": "1"}
    assert check(country, [field], document=Document.from_text(text)).unit == unit


def amounts(rows: dict[str, int]) -> list[dict[str, Any]]:
    return [
        {"name": f"{row}.current", "type": "amount", "value": str(value)}
        for row, value in rows.items()
    ]


def sums(report: Report) -> list[Status]:
    return [r.status for r in report.results if r.check == "sum"]


def filled(country: str, form: str, leaves: dict[str, int]) -> dict[str, int]:
    """Every row of a form at zero, then the given rows."""
    rows = {
        row: 0
        for r in load_pack(country).forms[form].relations
        for row in (r.total, *r.plus, *r.minus)
    }
    return rows | leaves


PERIOD = {"end": "2025-12-31"}


@pytest.mark.parametrize(
    ("country", "form", "leaves", "total"),
    [
        (
            "PL",
            "pl.uor_small.income_by_nature",
            {"rzis.A": 100, "rzis.B": 60, "rzis.C": 40, "rzis.H": 40, "rzis.J": 40},
            "rzis.C",
        ),
        (
            "PL",
            "pl.uor.balance_sheet",
            {"aktywa.razem": 100, "pasywa.B": 30, "pasywa.A": 70},
            "pasywa.A",
        ),
        ("HU", "hu.c2000.balance_sheet_b", {"merleg.B": 100, "merleg.F": 100,
                                            "merleg.G": 100}, "merleg.F"),
        ("UA", "ua.psbo25_small.income_statement", {"f2.2000": 100, "f2.2280": 100,
                                                    "f2.2290": 100, "f2.2350": 100}, "f2.2280"),
    ],
)  # fmt: skip
def test_form_sums(country: str, form: str, leaves: dict[str, int], total: str) -> None:
    rows = filled(country, form, leaves)
    good = check(country, amounts(rows), form=form, period=PERIOD)
    assert set(sums(good)) == {PASS}
    bad = check(country, amounts(rows | {total: rows[total] + 1}), form=form, period=PERIOD)
    assert FAIL in sums(bad)
    del rows[total]
    assert UNKNOWN in sums(check(country, amounts(rows), form=form, period=PERIOD))


@pytest.mark.parametrize("country", ["PL", "DE", "HU", "UA"])
def test_every_form_can_be_satisfied_and_broken(country: str) -> None:
    for name, form in load_pack(country).forms.items():
        assert form.source and form.relations, name
        rows = filled(country, name, {})
        report = check(country, amounts(rows), form=name, period=PERIOD)
        assert set(sums(report)) == {PASS}, name


UA_FORM = "ua.psbo1.income_statement"


def ukrainian(rows: dict[str, int], drop: tuple[str, ...] = ()) -> Report:
    everything = filled("UA", UA_FORM, rows)
    for row in drop:
        del everything[row]
    return check("UA", amounts(everything), form=UA_FORM, period=PERIOD)


def exclusive(report: Report, row: str) -> list[str]:
    return [
        r.reason for r in report.results if r.check == "exclusive" and f"{row}.current" in r.fields
    ]


# A gross loss of 40: the loss row holds a positive figure and the profit row is blank.
LOSS = {"f2.2000": 60, "f2.2050": 100, "f2.2095": 40, "f2.2195": 40, "f2.2295": 40,
        "f2.2355": 40, "f2.2465": 0, "f2.2460": 40,
        "f2.2400": 40, "f2.2450": 40}  # fmt: skip


def test_loss_row_with_blank_profit_row() -> None:
    blank = ("f2.2090", "f2.2190", "f2.2290", "f2.2350")
    report = ukrainian(LOSS, drop=blank)
    assert set(sums(report)) == {PASS}
    assert exclusive(report, "f2.2095") == []  # the blank row was not extracted


def test_profit_and_loss_both_filled_fails() -> None:
    assert exclusive(ukrainian(LOSS | {"f2.2090": 5}), "f2.2095") == ["exclusive_rows"]


def test_negative_loss_fails() -> None:
    assert exclusive(ukrainian(LOSS | {"f2.2095": -40}), "f2.2095") == ["negative_row"]


def test_neither_profit_nor_loss_is_unknown() -> None:
    assert UNKNOWN in sums(ukrainian(LOSS, drop=("f2.2090", "f2.2095")))


@pytest.mark.parametrize(
    ("country", "printed", "value", "expected"),
    [
        ("PL", "Spółka Łódź", "Spolka Lodz", (FAIL, "diacritics_differ")),
        ("DE", "Müller GmbH", "Muller GmbH", (FAIL, "diacritics_differ")),
        ("HU", "Győr Kft.", "Györ Kft.", (FAIL, "diacritics_differ")),
        ("UA", "ТОВ Мрія", "ТОВ Мрія", (PASS, "found")),
        ("UA", "ТОВ МАРКА", "TOB MAPKA", (FAIL, "script_differs")),
        ("UA", "ТОВ Мрія", "ТОВ Зоря", (FAIL, "not_found")),
    ],
)
def test_letters(country: str, printed: str, value: str, expected: tuple[Status, str]) -> None:
    field = {"name": "n", "type": "text", "value": value}
    report = check(country, [field], document=Document.from_text(printed))
    assert [(r.status, r.reason) for r in report.results if r.check == "source"] == [expected]


def test_latin_letter_inside_a_cyrillic_word_fails() -> None:
    field = {"name": "n", "type": "text", "value": "Мрiя"}  # the i is Latin
    report = check("UA", [field], document=Document.from_text("Мрія"))
    assert [r.reason for r in report.results if r.check == "script"] == ["mixed_script"]
    assert report.status is FAIL


@pytest.mark.parametrize(
    ("country", "name", "day", "amount", "printed_amount", "unit_line"),
    [
        ("PL", "Zmyślona Żółć sp. z o.o.", "31 grudnia 2025 r.", "1234567.50", "1 234 567,50",
         "w tys. zł"),
        ("DE", "Erfundene Müßig GmbH", "31. Dezember 2025", "1234567.50", "1.234.567,50",
         "in TEUR"),
        ("HU", "Kitalált Őrült Kft.", "2025. december 31.", "1234567", "1 234 567",
         "adatok ezer forintban"),
        ("UA", "ТОВ Вигадана Їжа", "31 грудня 2025 року", "1234567.5", "1 234 567,5",
         "тис. грн"),
    ],
)  # fmt: skip
def test_pdf_round_trip(
    tmp_path: Path,
    country: str,
    name: str,
    day: str,
    amount: str,
    printed_amount: str,
    unit_line: str,
) -> None:
    pdfmetrics.registerFont(TTFont("DejaVu", str(FONT)))
    canvas = Canvas(str(tmp_path / "a.pdf"))
    canvas.setFont("DejaVu", 10)
    canvas.drawString(40, 800, name)
    canvas.drawString(40, 780, day)
    canvas.drawString(40, 760, unit_line)
    canvas.drawString(40, 740, "A")
    canvas.drawRightString(500, 740, printed_amount)
    canvas.showPage()
    canvas.save()
    report = check(
        country,
        [
            {"name": "name", "type": "text", "value": name, "page": 1},
            {"name": "date", "type": "date", "value": "2025-12-31", "text": day, "page": 1},
            {"name": "a", "type": "amount", "value": amount, "text": printed_amount, "page": 1},
        ],
        document=Document.from_pdf(tmp_path / "a.pdf"),
    )
    rest = [r for r in report.results if r.status is not PASS]
    assert [(r.check, r.reason) for r in rest] == [("form", "no_relations")], rest
    assert {f.status for f in report.fields} == {PASS}
    assert report.unit == 1000


@pytest.mark.parametrize(
    ("country", "text", "unit"),
    [
        ("DE", "31.12.2025 EUR 31.12.2024 TEUR", None),
        ("DE", "Angaben in EUR Mio.", 1000000),
        ("DE", "Werte in EUR Tausend", 1000),
        ("HU", "Adatok forintban. Bírság: 500 ezer Ft", 1),
        ("UA", "Одиниця виміру: грн. Штраф 17 тис. грн.", 1),
        ("PL", "Dane w mln zł. Kapitał wyrażony w złotych", 1000000),
        ("PL", "kredytów zł 500", None),
        ("SK", "pokuta v tisícoch eur", None),
    ],
)
def test_units_come_only_from_a_statement_of_units(
    country: str, text: str, unit: int | None
) -> None:
    field = {"name": "a", "type": "amount", "value": "1"}
    assert check(country, [field], document=Document.from_text(text)).unit == unit


def date_status(country: str, printed: str, value: str) -> list[Status]:
    field = {"name": "d", "type": "date", "value": value}
    report = check(country, [field], document=Document.from_text(printed))
    return [r.status for r in report.results if r.check == "source"]


@pytest.mark.parametrize(
    ("country", "printed", "expected"),
    [
        ("PL", "31.12.2025r.", PASS),
        ("PL", "31-12-2025", UNKNOWN),
        ("PL", "30 VI 2025", UNKNOWN),
        ("UA", "31.12.2025р.", PASS),
        ("UA", "«31» грудня 2025", UNKNOWN),
        ("DE", "31. Dez. 2025", UNKNOWN),
        ("DE", "1. Januar bis 31. Dezember 2025", PASS),
        ("HU", "2025. XII. 31. napján", UNKNOWN),
        ("HU", "2025. január 1. - december 31.", UNKNOWN),
        ("PL", "31 pazdziernika, października", UNKNOWN),
        ("PL", "131 grudnia 2025", UNKNOWN),
        ("PL", "31 grudnia 20256", UNKNOWN),
        ("HU", "12025. 12. 31.", UNKNOWN),
    ],
)
def test_printed_dates(country: str, printed: str, expected: Status) -> None:
    value = "2025-06-30" if "VI " in printed else "2025-12-31"
    assert date_status(country, printed, value) == [expected]


def test_decomposed_letters_are_read() -> None:
    assert date_status("DE", "1. Ma\u0308rz 2025", "2025-03-01") == [PASS]


@pytest.mark.parametrize(
    ("printed", "value"),
    [("2024. 10. 01. 2025. 09. 30.", "2025-01-10"), ("2025. december 3 500 ezer", "2025-12-03")],
)
def test_dates_are_not_assembled_from_neighbours(printed: str, value: str) -> None:
    assert PASS not in date_status("HU", printed, value)


@pytest.mark.parametrize("printed", ["(1 234,50)", "1.234,50€"])
def test_bracketed_decimals_are_unclear(printed: str) -> None:
    field = {"name": "a", "type": "amount", "value": "1234.5"}
    report = check("DE", [field], document=Document.from_text(printed))
    assert [r.status for r in report.results if r.check == "source"] == [UNKNOWN]


@pytest.mark.parametrize(
    ("country", "kind", "printed", "value"),
    [
        ("UA", "text", "Здоров’я", "Здоров'я"),
        ("UA", "text", "Здоровʼя", "Здоров’я"),
        ("DE", "tax_id", "151/815/08156", "15181508156"),
    ],
)
def test_punctuation_variants(country: str, kind: str, printed: str, value: str) -> None:
    field = {"name": "x", "type": kind, "value": value}
    report = check(country, [field], document=Document.from_text(printed))
    assert [r.status for r in report.results if r.check == "source"] == [PASS]


@pytest.mark.parametrize(("country", "value"), [("DE", "393/486/23104"), ("UA", "123456789012")])
def test_numbers_of_another_kind_stay_unknown(country: str, value: str) -> None:
    report = check(country, [{"name": "id", "type": "tax_id", "value": value}])
    assert [r.status for r in report.results if r.check == "identifier"] == [UNKNOWN]


def test_zero_profit_row_alone_says_nothing_about_the_loss() -> None:
    report = ukrainian(LOSS | {"f2.2090": 0}, drop=("f2.2095",))
    assert UNKNOWN in sums(report)
    assert FAIL not in [r.status for r in report.results if "f2.2090.current" in r.fields]
    assert exclusive(report, "f2.2090") == []
