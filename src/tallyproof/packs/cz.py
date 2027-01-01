"""Czech Republic.

Sources, all read on 2026-12-30.

Statements: decree 500/2002 Sb., version in force from 2024-01-01 (amended by
443/2023), https://e-sbirka.gov.cz/sb/2002/500/2024-01-01 . Section 4(10) states
the two identities used here; section 4(9) says amounts are in whole thousands,
or millions for very large units. The annexes list items but state no sums, so
no subtotal is shipped (see TODO.md). Rows are the row numbers of the Ministry
of Finance code lists, validity 2026,
https://adisspr.mfcr.cz/dpr/adis/idpr_pub/hlib/uv_info/uv_info.faces

IČO check digit: Ministry of Finance, "Přehled chybových hlášení ... ISP, ISPSZ
a ISSPr", version 2026-12, error EL031,
https://www.mfcr.cz/assets/attachments/2026-12-10_Chybovnik-ISP-2026.pdf

DIČ: Act 280/2009 Sb. section 130, version from 2026-01-01: "CZ" and a general
identifier, which for a legal person is the IČO, or one assigned by the tax
office. https://e-sbirka.gov.cz/sb/2009/280

Month names: Internetová jazyková příručka (ÚJČ), https://prirucka.ujc.cas.cz ;
nominative and genitive also in Unicode CLDR 49.1, ``cs.xml``.

Numbers: https://prirucka.ujc.cas.cz/?id=791 (decimal comma, spaces) and
https://prirucka.ujc.cas.cz/?id=786 (dots between groups for money).
"""

from __future__ import annotations

import re

from stdnum.cz import dic

from ..locales import Locale, month_table
from ..model import Relation, Status
from . import DocumentForm, Form, Pack, Verdict
from .common import check_iban, compact, unconfirmed, units
from .cz_invoice import check_invoice, rate_source


def valid_ico(number: str) -> bool:
    """Eight digits, the last one a check digit (Ministry of Finance, error EL031)."""
    if not re.fullmatch(r"[0-9]{8}", number):
        return False
    total = sum(int(d) * weight for weight, d in enumerate(reversed(number[:7]), start=2))
    check = {0: 1, 1: 0, 10: 1}.get(total % 11, 11 - total % 11)
    return int(number[7]) == check


def check_company_id(value: str) -> Verdict:
    number = compact(value)
    if valid_ico(number):
        return Verdict(
            Status.PASS, "checksum_ok", "valid IČO check digit; existence is not checked"
        )
    return Verdict(Status.FAIL, "checksum_failed", f"{value!r} is not a valid IČO")


def check_vat_id(value: str) -> Verdict:
    number = compact(value)
    if not number.startswith("CZ"):
        return Verdict(Status.FAIL, "format", f"a Czech DIČ starts with CZ: {value!r}")
    stem = number.removeprefix("CZ")
    if valid_ico(stem):
        return Verdict(
            Status.PASS, "checksum_ok", "CZ followed by a valid IČO; registration is not checked"
        )
    return unconfirmed(dic.is_valid(number), "DIČ")


LOCALE = Locale(
    decimal=",",
    groups=(" ",),
    ambiguous_groups=(".",),
    months=month_table(
        "leden únor březen duben květen červen červenec srpen září říjen listopad prosinec",
        "ledna února března dubna května června července srpna září října listopadu prosince",
        "lednu únoru březnu dubnu květnu červnu červenci srpnu září říjnu listopadu prosinci",
    ),
)

_SOURCE = "Decree 500/2002 Sb. section 4(10)"
_NET = ("current", "previous")
_BALANCE = (
    Relation(total="aktiva.001", plus=("pasiva.001",), columns=_NET, label="assets = liabilities"),
)


def _result_link(row: str) -> Relation:
    return Relation(
        total=f"vzz.{row}",
        plus=("pasiva.022",),
        columns=_NET,
        label="profit for the period = balance sheet A.V.",
    )


def _form(*relations: Relation) -> Form:
    return Form(source=_SOURCE, relations=relations, valid_from="2024-01-01")


PACK = Pack(
    code="CZ",
    locale=LOCALE,
    identifiers={"company_id": check_company_id, "vat_id": check_vat_id, "iban": check_iban},
    forms={
        "cz.500_2002.balance_sheet": _form(*_BALANCE),
        "cz.500_2002.statements_by_nature": _form(*_BALANCE, _result_link("055")),
        "cz.500_2002.statements_by_function": _form(*_BALANCE, _result_link("033")),
    },
    documents={
        "cz.invoice": DocumentForm(
            source="Act 235/2004 Sb. and ČNB decree 169/2011 Sb.",
            valid_from="2019-04-01",
            check=check_invoice,
            find=rate_source,
        )
    },
    units=units(
        r"vykazují|údaje|částky",
        (r"v\s+(?:celých\s+)?(?:tisících|tis\.)\s*Kč", 1000),
        (r"v\s+(?:celých\s+)?(?:milionech|milion\.|mil\.)\s*Kč", 1000000),
        (r"v\s+celých\s+korunách", 1),
    ),
)
