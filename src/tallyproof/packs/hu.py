"""Hungary.

Sources, all read on 2026-12-30.

Statements: annexes of Act C of 2000 on Accounting as replaced by Act CI of 2015
(Magyar Közlöny 2015/97), for business years from 2016. Later amendments were
NOT checked, so this is not a verified current consolidated text.
https://magyarkozlony.hu/hivatalos-lapok/f376aeab6ab52c3920968088cb8206225534c35e/dokumentumok/7e2de93ff7e71121b7fa81a939aca74677ce3f3e/letoltes
Balance sheet "A" prints no sums; only rows F and G of balance sheet "B" do.

Units: section 20(2) of the Act: thousands of forints, millions for very large
undertakings. This section and decree 24/2006 below were read as first
promulgated.

Adószám check digit: National Tax and Customs Administration (NAV), developer
recommendation for invoicing software,
https://nav.gov.hu/pfile/file?path=%2Fado%2Fafa%2FSzamlazo_Fejlesztoi_Ajanlas_v1.0
It does not say what to do when the calculation gives 10, so that case is
unknown. Community VAT number: HU and the first eight digits (NAV leaflet 27,
2026-01-29).

Cégjegyzékszám: ten digits starting with the court 01-20, decree 24/2006 (V. 18.)
IM section 9.

Dates: Hungarian Academy of Sciences, AkH 12, sections 295-297,
https://helyesiras.mta.hu/helyesiras/default/akh12 ; Unicode CLDR 49.1.
"""

from __future__ import annotations

import re

from ..locales import Locale, month_table
from ..model import Relation, Status
from . import Form, Pack, Verdict, hu_forms
from .common import check_iban, compact, units

_WEIGHTS = (9, 7, 3, 1, 9, 7, 3)


def _check_stem(stem: str, what: str) -> Verdict:
    total = sum(int(d) * w for d, w in zip(stem[:7], _WEIGHTS, strict=True))
    if total % 10 == 0:
        return Verdict(
            Status.UNKNOWN, "rule_unverified", "the source does not cover this check digit case"
        )
    if int(stem[7]) == 10 - total % 10:
        return Verdict(Status.PASS, "checksum_ok", f"valid {what} check digit; not looked up")
    return Verdict(Status.FAIL, "checksum_failed", f"the check digit of the {what} is wrong")


def check_tax_id(value: str) -> Verdict:
    number = compact(value)
    if not re.fullmatch(r"\d{11}", number):
        return Verdict(Status.FAIL, "format", f"an adószám has eleven digits: {value!r}")
    return _check_stem(number[:8], "adószám")


def check_vat_id(value: str) -> Verdict:
    number = compact(value)
    if not re.fullmatch(r"HU\d{8}", number):
        return Verdict(Status.FAIL, "format", f"HU and eight digits expected: {value!r}")
    return _check_stem(number[2:], "community VAT number")


def check_company_id(value: str) -> Verdict:
    number = compact(value)
    if not re.fullmatch(r"(0[1-9]|1\d|20)\d{8}", number):
        return Verdict(Status.FAIL, "format", f"not a cégjegyzékszám: {value!r}")
    return Verdict(
        Status.UNKNOWN, "rule_unverified", "the format is right; no check digit rule was found"
    )


_END = r"(?:\.|-(?:a|e|i|án|én|ig|tól|től)\b)?"

LOCALE = Locale(
    decimal=",",
    groups=(" ",),
    ambiguous_groups=(".",),
    months={
        **month_table(
            "január február március április május június július augusztus szeptember október "
            "november december",
            "jan febr márc ápr máj jún júl aug szept okt nov dec",
        ),
    },
    day_first=False,
    date_patterns=(
        re.compile(rf"(?P<y>\d{{4}})\. ?(?P<m>\d{{1,2}})\. ?(?P<d>\d{{1,2}}){_END}"),
        re.compile(rf"(?P<y>\d{{4}})\.? (?P<m>[^\W\d_]+)\.? (?P<d>\d{{1,2}}){_END}"),
    ),
)


def _form(relations: tuple[Relation, ...]) -> Form:
    return Form(
        source="Act C of 2000, annexes as replaced by Act CI of 2015",
        relations=relations,
        valid_from="2016-12-31",
    )


PACK = Pack(
    code="HU",
    locale=LOCALE,
    identifiers={
        "company_id": check_company_id,
        "tax_id": check_tax_id,
        "vat_id": check_vat_id,
        "iban": check_iban,
    },
    forms={
        "hu.c2000.balance_sheet_b": _form(hu_forms.BALANCE_B),
        "hu.c2000.income_by_nature": _form(hu_forms.INCOME_BY_NATURE),
        "hu.c2000.income_by_function": _form(hu_forms.INCOME_BY_FUNCTION),
    },
    units=units(
        r"adatok(?:\s+az?)?",
        (r"(?:ezer\s+(?:forint|Ft)|eFt|E\s?Ft)", 1000),
        (r"millió\s+(?:forint|Ft)", 1000000),
        (r"(?:forint(?:ban)?|Ft-ban)(?!\w)", 1),
    ),
)
