"""Checks of Czech invoices.

Only rules marked verified in ``INVOICE-RULES.md`` decide anything here. Sources,
read on 2027-01-01:

VAT rates and computation: act 235/2004 Sb., sections 36(5), 37 and 47, version
in force from 2027-01-01, https://e-sbirka.gov.cz/sb/2004/235/2027-01-01 ; the
same rates and coefficients in the versions of 2024-01-01, 2025-01-01,
2025-07-01 and 2026-01-01. Rates 21, 15 and 10 % from 2019-04-01 to 2023-12-31:
General Financial Directorate information on the 2019 amendments and on the 2024
rates (guidance, not the text of the act).

Account numbers and IBAN: Czech National Bank decree 169/2011 Sb., sections 4 to
6 and the annex, promulgated text,
https://www.cnb.cz/export/sites/cnb/cs/platebni-styk/.galleries/pravni_predpisy/download/vyhl_169_2011.pdf

Variable symbol: a recommendation of the Czech National Bank and the Czech Banking
Association only, so it never decides.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from datetime import date
from decimal import Decimal, localcontext

from ..document import Document
from ..locales import ParseError, parse_canonical, parse_iso
from ..model import CheckResult, Evidence, ExtractedField, Extraction, Status
from .common import compact

_ACT = "act 235/2004 Sb."
_RATES = (
    (date(2024, 1, 1), (Decimal(21), Decimal(12))),
    (date(2019, 4, 1), (Decimal(21), Decimal(15), Decimal(10))),
)
_LINE = re.compile(r"vat([1-9][0-9]*)_(base|rate|tax|total)")
_TOTALS = ("total_base", "total_tax", "total", "rounding")
_ACCOUNT = re.compile(r"(?:([0-9]{1,6})-)?([0-9]{2,10})/([0-9]{4})")
_WEIGHTS = (1, 2, 4, 8, 5, 10, 9, 7, 3, 6)
_CENT = Decimal("0.01")


def _result(
    check: str, status: Status, reason: str, message: str, fields: tuple[str, ...] = ()
) -> CheckResult:
    return CheckResult(check=check, status=status, reason=reason, message=message, fields=fields)


def rate_source(item: ExtractedField, document: Document | None) -> CheckResult | None:
    """A rate printed with its percent sign. ``None`` leaves it to the usual search."""
    match = _LINE.fullmatch(item.name)
    value = str(item.value)
    if not (document and match and match[2] == "rate" and value.isdecimal()):
        return None
    printed = re.compile(rf"(?<![\d.,])(?<!\d ){value} ?%")
    found = [
        Evidence(page=page.number, text=m[0], start=m.start(), end=m.end())
        for page in document.pages
        if page.readable and item.page in (None, page.number)
        for m in printed.finditer(page.text)
    ]
    if not found:
        return None
    return CheckResult(
        check="source",
        status=Status.PASS,
        reason="found",
        message="rate is printed in the document",
        fields=(item.name,),
        evidence=tuple(found[:5]),
    )


def check_invoice(extraction: Extraction) -> list[CheckResult]:
    """Rules of one invoice. Where nothing can be compared, nothing is claimed."""
    results: list[CheckResult] = []
    values = {f.name: f for f in extraction.fields}
    amounts: dict[str, Decimal] = {}
    lines: set[int] = set()
    for item in extraction.fields:
        match = _LINE.fullmatch(item.name)
        if match is None and item.name not in _TOTALS:
            if item.type == "amount":
                results.append(
                    _result(
                        "invoice",
                        Status.UNKNOWN,
                        "field_not_checked",
                        f"{item.name} is not a name the invoice rules know",
                        (item.name,),
                    )
                )
            continue
        if match:
            lines.add(int(match[1]))
        try:
            amounts[item.name] = parse_canonical(item.value)
        except ParseError as error:
            results.append(
                _result("invoice", Status.UNKNOWN, error.reason, str(error), (item.name,))
            )

    supply = _day(values.get("supply_date"))
    for number in sorted(lines):
        results.extend(_line(f"vat{number}_", amounts, supply, extraction.tolerance))
    results.extend(_totals(sorted(lines), amounts, extraction.tolerance))
    if not lines and "total" not in amounts:
        results.append(_result("invoice", Status.UNKNOWN, "no_amounts", "no VAT line and no total"))
    results.extend(_payment(values))
    return results


def _day(item: ExtractedField | None) -> date | None:
    try:
        return parse_iso(str(item.value)) if item else None
    except ParseError:
        return None


def _line(
    prefix: str, amounts: Mapping[str, Decimal], supply: date | None, tolerance: Decimal
) -> list[CheckResult]:
    names = {part: prefix + part for part in ("base", "rate", "tax", "total")}
    base, rate, tax, total = (amounts.get(names[p]) for p in ("base", "rate", "tax", "total"))
    results = []
    rates = next((r for start, r in _RATES if supply and supply >= start), None)
    if rate is not None:
        field = (names["rate"],)
        if supply is None:
            status, reason = Status.UNKNOWN, "no_supply_date"
            message = "no supply date, so the rates in force are not known"
        elif rates is None:
            status, reason = Status.UNKNOWN, "period_not_verified"
            message = f"no verified rates for {supply}"
        elif rate == 0:
            status, reason = Status.UNKNOWN, "rate_zero"
            message = "exemption and reverse charge are not checked"
        elif rate in rates:
            status, reason = Status.PASS, "rate_ok"
            message = f"{rate} % is a rate in force on {supply} ({_ACT} section 47)"
        else:
            listed = ", ".join(f"{r} %" for r in rates)
            status, reason = Status.FAIL, "rate_not_in_force"
            message = f"{rate} % is not a rate on {supply}, the rates are {listed}"
        results.append(_result("vat_rate", status, reason, message, field))

    if base is None or rate is None or tax is None:
        present = tuple(names[p] for p in ("base", "rate", "tax") if names[p] in amounts)
        results.append(
            _result(
                "vat_tax",
                Status.UNKNOWN,
                "rows_missing",
                f"{prefix[:-1]}: base, rate and tax are needed",
                present,
            )
        )
    else:
        fields = (names["base"], names["rate"], names["tax"])
        with localcontext(prec=60):
            from_base = abs(tax - base * rate / 100)
            from_total = None
            if total is not None and rate > 0:
                from_total = abs(tax - (total - total / (1 + rate / 100)))
        if rates is None or rate == 0:
            status, reason = Status.UNKNOWN, "rule_not_applicable"
            message = "the tax cannot be computed without a verified rate and date"
        elif from_base < _CENT or (from_total is not None and from_total < _CENT):
            status, reason = Status.PASS, "tax_ok"
            message = f"tax follows from the {prefix[:-1]} amounts ({_ACT} section 37)"
        else:
            # The act states no rounding rule, so a difference is not decided.
            status, reason = Status.UNKNOWN, "tax_differs"
            message = f"{prefix[:-1]}: {tax} stated, base times rate is {base * rate / 100}"
        results.append(_result("vat_tax", status, reason, message, fields))

    if base is not None and tax is not None and total is not None:
        fields = (names["base"], names["tax"], names["total"])
        results.append(_sum(f"{prefix[:-1]} total", total, base + tax, tolerance, fields))
    return results


def _sum(
    title: str, stated: Decimal, computed: Decimal, tolerance: Decimal, fields: tuple[str, ...]
) -> CheckResult:
    if abs(stated - computed) <= tolerance:
        return _result("sum", Status.PASS, "sum_ok", f"{title}: adds up", fields)
    return _result(
        "sum",
        Status.FAIL,
        "sum_differs",
        f"{title}: {stated} stated, {computed} computed",
        fields,
    )


def _totals(
    lines: list[int], amounts: Mapping[str, Decimal], tolerance: Decimal
) -> list[CheckResult]:
    results = []
    for name, part in (("total_base", "base"), ("total_tax", "tax")):
        terms = [f"vat{n}_{part}" for n in lines]
        if name in amounts and terms:
            if all(t in amounts for t in terms):
                computed = sum((amounts[t] for t in terms), Decimal(0))
                results.append(_sum(name, amounts[name], computed, tolerance, (name, *terms)))
            else:
                results.append(
                    _result("sum", Status.UNKNOWN, "rows_missing", f"{name}: a line is incomplete")
                )
    if "total" not in amounts:
        return results

    total = amounts["total"]
    terms = [f"vat{n}_{part}" for n in lines for part in ("base", "tax")]
    if not lines:
        terms = ["total_base", "total_tax"]
    if not all(t in amounts for t in terms):
        results.append(
            _result("sum", Status.UNKNOWN, "rows_missing", "total: a part is missing", ("total",))
        )
        return results
    computed = sum((amounts[t] for t in terms), Decimal(0))
    rounding = amounts.get("rounding")
    fields = ("total", *terms)
    whole = total == total.to_integral_value()
    if rounding is not None:
        if abs(rounding) >= 1 or not whole:
            results.append(
                _result(
                    "sum",
                    Status.UNKNOWN,
                    "rounding_unclear",
                    "only cash rounding of the total to whole crowns is known (section 36(5))",
                    ("rounding", *fields),
                )
            )
            return results
        computed += rounding
        fields = ("rounding", *fields)
    elif whole and 0 < abs(total - computed) < 1:
        results.append(
            _result(
                "sum",
                Status.UNKNOWN,
                "cash_rounding",
                f"total: {total} stated, {computed} computed, possibly rounded in cash",
                fields,
            )
        )
        return results
    results.append(_sum("total", total, computed, tolerance, fields))
    return results


def valid_account(prefix: str, number: str) -> bool:
    """Both parts pass the weighted test of the annex of decree 169/2011 Sb."""

    def divisible(part: str) -> bool:
        return sum(int(d) * w for d, w in zip(reversed(part), _WEIGHTS, strict=False)) % 11 == 0

    return sum(d != "0" for d in number) >= 2 and divisible(number) and divisible(prefix or "0")


def _payment(values: Mapping[str, ExtractedField]) -> list[CheckResult]:
    results = []
    account = values.get("account")
    if account:
        # Only spaces are dropped: the hyphen separates the prefix.
        match = _ACCOUNT.fullmatch("".join(str(account.value).split()))
        if match is None:
            results.append(
                _result(
                    "account",
                    Status.UNKNOWN,
                    "format",
                    "not a domestic account number such as 19-2000145399/0800",
                    ("account",),
                )
            )
        else:
            prefix, number, bank = match[1] or "", match[2], match[3]
            if valid_account(prefix, number):
                status, reason = Status.PASS, "checksum_ok"
                message = "valid account number check digits; existence is not checked"
            else:
                status, reason = Status.FAIL, "checksum_failed"
                message = f"{account.value!r} is not a valid account number"
            results.append(_result("account", status, reason, message, ("account",)))
            iban = values.get("iban")
            if iban:
                printed = compact(str(iban.value))
                fields = ("account", "iban")
                if not (printed.startswith("CZ") and len(printed) == 24):
                    status, reason = Status.UNKNOWN, "iban_not_czech"
                    message = "only a Czech IBAN can be compared with the account number"
                elif printed[4:] == bank + prefix.zfill(6) + number.zfill(10):
                    status, reason = Status.PASS, "same_account"
                    message = "IBAN and account number name the same account"
                else:
                    status, reason = Status.FAIL, "iban_differs"
                    message = "IBAN and account number name different accounts"
                results.append(_result("iban_account", status, reason, message, fields))

    symbol = values.get("variable_symbol")
    if symbol and not re.fullmatch(r"[0-9]{1,10}", str(symbol.value)):
        results.append(
            _result(
                "variable_symbol",
                Status.UNKNOWN,
                "symbol_format",
                "banks recommend at most 10 digits; no binding rule was found",
                ("variable_symbol",),
            )
        )
    return results
