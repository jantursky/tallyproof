import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from tallyproof import Document, Extraction, Status, load_pack, verify
from tallyproof.locales import ParseError, parse_date

PASS, FAIL, UNKNOWN = Status.PASS, Status.FAIL, Status.UNKNOWN
EXAMPLES = Path(__file__).parent.parent / "examples"


@pytest.mark.parametrize(
    ("country", "kind", "value", "expected"),
    [
        # Invented numbers chosen only for their check digits.
        ("CZ", "company_id", "99999994", PASS),
        ("CZ", "company_id", "99999995", FAIL),
        ("CZ", "company_id", "123", FAIL),
        ("CZ", "vat_id", "CZ99999994", PASS),
        ("CZ", "vat_id", "99999994", FAIL),
        ("CZ", "vat_id", "CZ99999995", UNKNOWN),
        ("CZ", "tax_id", "1234567890", UNKNOWN),
        ("SK", "company_id", "99999994", UNKNOWN),
        ("SK", "company_id", "x", UNKNOWN),
        ("SK", "vat_id", "SK1234567890", UNKNOWN),
        ("SK", "vat_id", "SK123", FAIL),
        ("SK", "tax_id", "1234567890", UNKNOWN),
        ("SK", "iban", "GB82 WEST 1234 5698 7654 32", PASS),
        ("CZ", "iban", "GB82 WEST 1234 5698 7654 33", FAIL),
    ],
)
def test_identifiers(country: str, kind: str, value: str, expected: Status) -> None:
    extraction = Extraction.model_validate(
        {"country": country, "fields": [{"name": "id", "type": kind, "value": value}]}
    )
    (result,) = [r for r in verify(extraction).results if r.check == "identifier"]
    assert result.status is expected


@pytest.mark.parametrize(
    "number",
    [
        "00000001",  # sum 0, remainder 0, check digit 1
        "00000060",  # sum 12, remainder 1, check digit 0
        "00000051",  # sum 10, remainder 10, check digit 1
        "00000019",  # sum 2, remainder 2, check digit 9
    ],
)
def test_czech_ico_remainders(number: str) -> None:
    check = load_pack("cz").identifiers["company_id"]
    wrong = number[:-1] + str((int(number[-1]) + 1) % 10)
    assert check(number).status is PASS
    assert check(wrong).status is FAIL


MONTHS = {
    "SK": ("31. december 2025", "31. decembra 2025", "31. DECEMBRA 2025"),
    "CZ": ("31. prosinec 2025", "31. prosince 2025", "31. Prosince 2025"),
}


@pytest.mark.parametrize("country", MONTHS)
def test_month_cases(country: str) -> None:
    locale = load_pack(country).locale
    for text in MONTHS[country]:
        assert parse_date(text, locale) == date(2025, 12, 31)
    assert len(set(locale.months.values())) == 12
    with pytest.raises(ParseError):
        parse_date("31. grudnia 2025", locale)  # Polish, not part of this pack
    with pytest.raises(ParseError):
        parse_date("31. decembr 2025", locale)


@pytest.mark.parametrize(
    ("country", "text", "unit"),
    [
        ("SK", "uvádzajú v celých eurách", 1),
        ("SK", "v tisícoch eur", 1000),
        ("SK", "v tisícoch kusov", None),
        ("CZ", "(v celých tisících Kč)", 1000),
        ("CZ", "v tis. Kč", 1000),
        ("CZ", "v mil. Kč", 1000000),
        ("CZ", "v Praze", None),
        ("CZ", "v tis. ks", None),
    ],
)
def test_units(country: str, text: str, unit: int | None) -> None:
    extraction = Extraction.model_validate(
        {"country": country, "fields": [{"name": "a", "type": "amount", "value": "1"}]}
    )
    assert verify(extraction, Document.from_text(text)).unit == unit


def czech(profit_row: str, profit: str, form: str, end: str = "2025-12-31") -> Extraction:
    rows = {"aktiva.001": "500", "pasiva.001": "500", "pasiva.022": "70", profit_row: profit}
    return Extraction.model_validate(
        {
            "country": "CZ",
            "form": form,
            "period": {"end": end},
            "fields": [
                {"name": f"{row}.current", "type": "amount", "value": value}
                for row, value in rows.items()
            ],
        }
    )


@pytest.mark.parametrize(
    ("row", "form"),
    [
        ("vzz.055", "cz.500_2002.statements_by_nature"),
        ("vzz.033", "cz.500_2002.statements_by_function"),
    ],
)
def test_czech_identities(row: str, form: str) -> None:
    good = [r.status for r in verify(czech(row, "70", form)).results if r.check == "sum"]
    bad = [r.status for r in verify(czech(row, "71", form)).results if r.check == "sum"]
    assert good == [PASS, PASS]
    assert bad == [PASS, FAIL]
    old = verify(czech(row, "70", form, end="2023-12-31"))
    assert [r.reason for r in old.results if r.check == "form"] == ["form_validity"]


@pytest.mark.parametrize("country", ["SK", "CZ"])
def test_every_form_names_its_source_and_rows(country: str) -> None:
    for form in load_pack(country).forms.values():
        assert form.source and form.relations
        for relation in form.relations:
            assert relation.plus
            assert relation.total not in (*relation.plus, *relation.minus)


def sample() -> dict[str, Any]:
    data: dict[str, Any] = json.loads((EXAMPLES / "sk_micro.json").read_text(encoding="utf-8"))
    return data


def check_sample(data: dict[str, Any]) -> list[tuple[str, str]]:
    document = Document.from_pdf(EXAMPLES / "sk_micro.pdf")
    report = verify(Extraction.model_validate(data), document)
    return [(r.check, r.reason) for r in report.results if r.status is not PASS]


def test_sample_statement() -> None:
    assert check_sample(sample()) == [("identifier", "rule_unverified")]


def test_planted_error_is_caught_by_sum_and_source() -> None:
    data = sample()
    field = next(f for f in data["fields"] if f["name"] == "bs.005.current")
    field["value"] = str(int(field["value"]) + 1)
    del field["text"]
    problems = check_sample(data)
    assert ("sum", "sum_differs") in problems
    assert ("source", "not_found") in problems


def test_sample_generator_matches_committed_files(tmp_path: Path) -> None:
    import runpy

    script = runpy.run_path(str(EXAMPLES.parent / "scripts" / "make_sample.py"))
    script["main"](tmp_path)
    assert (tmp_path / "sk_micro.json").read_text() == (EXAMPLES / "sk_micro.json").read_text()


def test_unknown_country() -> None:
    with pytest.raises(LookupError, match="installed: cz, de, hu, pl, sk, ua"):
        load_pack("xx")
