"""Czech invoices: what the rules decide, and what they leave unknown."""

from typing import Any

import pytest

from tallyproof import Document, Extraction, Report, Status, load_pack, verify
from tallyproof.bench import invoices
from tallyproof.cli import main
from tallyproof.packs.cz_invoice import valid_account

PASS, FAIL, UNKNOWN = Status.PASS, Status.FAIL, Status.UNKNOWN

LINE = {"supply_date": "2027-01-15", "vat1_base": "100", "vat1_rate": "21", "vat1_tax": "21"}


def check(**values: Any) -> Report:
    fields = [
        {
            "name": name,
            "type": "amount" if name in ("vat_base", "rounding") else invoices._type(name),
            "value": value,
        }
        for name, value in values.items()
        if value is not None
    ]
    return verify(
        Extraction.model_validate({"country": "CZ", "form": "cz.invoice", "fields": fields})
    )


def reasons(report: Report, name: str) -> list[tuple[Status, str]]:
    return [(r.status, r.reason) for r in report.results if r.check == name]


@pytest.mark.parametrize(
    ("day", "rate", "status", "reason"),
    [
        ("2027-01-15", "21", PASS, "rate_ok"),
        ("2024-01-01", "12", PASS, "rate_ok"),
        ("2024-01-01", "15", FAIL, "rate_not_in_force"),
        ("2023-12-31", "15", PASS, "rate_ok"),
        ("2023-12-31", "12", FAIL, "rate_not_in_force"),
        ("2019-04-01", "10", PASS, "rate_ok"),
        ("2019-03-31", "10", UNKNOWN, "period_not_verified"),
        ("2027-01-15", "0", UNKNOWN, "rate_zero"),
        (None, "21", UNKNOWN, "no_supply_date"),
    ],
)
def test_rates_depend_on_the_supply_date(
    day: str | None, rate: str, status: Status, reason: str
) -> None:
    report = check(**LINE | {"supply_date": day, "vat1_rate": rate})
    assert reasons(report, "vat_rate") == [(status, reason)]


@pytest.mark.parametrize(
    ("base", "tax", "total", "status"),
    [
        ("100", "21", None, PASS),
        ("10.03", "2.11", None, PASS),  # 2.1063, rounded up
        ("82.64", "17.36", "100", PASS),  # computed from the total
        ("100", "21.01", None, UNKNOWN),  # no rounding rule, so not decided
        ("100", "121", None, UNKNOWN),
    ],
)
def test_tax(base: str, tax: str, total: str | None, status: Status) -> None:
    report = check(**LINE | {"vat1_base": base, "vat1_tax": tax, "vat1_total": total})
    assert [r for r, _ in reasons(report, "vat_tax")] == [status]


def test_a_line_without_its_tax_is_not_confirmed() -> None:
    report = check(**LINE | {"vat1_tax": None})
    assert reasons(report, "vat_tax") == [(UNKNOWN, "rows_missing")]


@pytest.mark.parametrize(
    ("total", "rounding", "status", "reason"),
    [
        ("121", None, PASS, "sum_ok"),
        ("131", None, FAIL, "sum_differs"),
        ("121.40", "0.40", UNKNOWN, "rounding_unclear"),
        ("123", "2", UNKNOWN, "rounding_unclear"),
    ],
)
def test_total(total: str, rounding: str | None, status: Status, reason: str) -> None:
    assert reasons(check(**LINE, total=total, rounding=rounding), "sum") == [(status, reason)]


def test_cash_rounding() -> None:
    line = LINE | {"vat1_base": "100.20", "vat1_tax": "21.04"}
    assert reasons(check(**line, total="121"), "sum") == [(UNKNOWN, "cash_rounding")]
    assert reasons(check(**line, total="121", rounding="-0.24"), "sum") == [(PASS, "sum_ok")]


def test_totals_of_the_lines() -> None:
    report = check(**LINE, total_base="100", total_tax="22")
    assert reasons(report, "sum") == [(PASS, "sum_ok"), (FAIL, "sum_differs")]
    report = check(**LINE | {"vat1_tax": None}, total_tax="21", total="121")
    assert reasons(report, "sum") == [(UNKNOWN, "rows_missing")] * 2


def test_totals_without_lines() -> None:
    report = check(total_base="100", total_tax="21", total="121")
    assert reasons(report, "sum") == [(PASS, "sum_ok")]


def test_nothing_to_check_is_not_a_pass() -> None:
    report = check(variable_symbol="1")
    assert reasons(report, "invoice") == [(UNKNOWN, "no_amounts")]
    assert report.status is UNKNOWN


def test_a_name_the_rules_do_not_know() -> None:
    report = check(**LINE, vat_base="100")
    assert (UNKNOWN, "field_not_checked") in reasons(report, "invoice")


def test_a_number_that_is_not_canonical() -> None:
    report = check(**LINE, total="1 210")
    assert (UNKNOWN, "not_canonical") in reasons(report, "invoice")


@pytest.mark.parametrize(
    ("prefix", "number", "valid"),
    [
        ("19", "2000145399", True),  # the example of the ČNB page on IBAN
        ("", "2000145399", True),
        ("18", "2000145399", False),
        ("19", "2000145398", False),
        ("", "0000000000", False),
    ],
)
def test_account_check_digits(prefix: str, number: str, valid: bool) -> None:
    assert valid_account(prefix, number) is valid


def test_account_and_iban() -> None:
    account = "19-2000145399/0800"
    report = check(account=account, iban="CZ65 0800 0000 1920 0014 5399")
    assert reasons(report, "account") == [(PASS, "checksum_ok")]
    assert reasons(report, "iban_account") == [(PASS, "same_account")]
    other = check(account="2000145399/0800", iban="CZ6508000000192000145399")
    assert reasons(other, "iban_account") == [(FAIL, "iban_differs")]
    foreign = check(account=account, iban="GB82WEST12345698765432")
    assert reasons(foreign, "iban_account") == [(UNKNOWN, "iban_not_czech")]
    assert reasons(check(account="19-2000145399"), "account") == [(UNKNOWN, "format")]
    assert reasons(check(account="18-2000145399/0800"), "account") == [(FAIL, "checksum_failed")]


def test_variable_symbol_never_decides() -> None:
    assert reasons(check(variable_symbol="2027000001"), "variable_symbol") == []
    assert reasons(check(variable_symbol="20270000012"), "variable_symbol") == [
        (UNKNOWN, "symbol_format")
    ]


def test_a_clean_invoice_passes() -> None:
    case = invoices.make(None, 1)
    assert verify(case.proposed, case.document).status is PASS


def test_rate_printed_without_a_space() -> None:
    case = invoices.make(None, 1)
    document = Document.from_text(case.pages[0].replace(" %", "%"))
    report = verify(case.proposed, document)
    rates = [f.status for f in report.fields if f.name.endswith("_rate")]
    assert rates == [PASS, PASS]


def test_benchmark_has_no_false_alarms(capsys: pytest.CaptureFixture[str]) -> None:
    results = invoices.run(documents=3)
    assert sum(t.false_alarms for t in results.values()) == 0
    assert results["clean"].unsure == 0
    assert results["rate no longer in force"].failed == 3
    assert main(["bench", "--suite", "invoice", "--documents", "1"]) == 0
    assert "| all |" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        main(["bench", "--suite", "invoice", "--scan", "light"])


def test_the_invoice_form_is_listed() -> None:
    form = load_pack("cz").documents["cz.invoice"]
    assert form.valid_from == "2019-04-01" and form.source
