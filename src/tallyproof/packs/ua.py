"""Ukraine.

Sources, all read on 2026-12-30.

Statement sums: control formulas in the XLS templates of the State Statistics
Service (forms 1, 2, 1-м, 2-м, 1-мс, 2-мс; Ministry of Finance orders 476 and
433 of 2013 among those cited), in use since the report for Q1 2024, no end date
found. https://stat.gov.ua/sites/default/files/2026-06/pdf_xsd_xls_2026_1.zip
The text of НП(С)БО 1 and 25 themselves could not be opened. "Of which" rows
(``>=``) are not checked, nor is the
insurers' row 2010, nor the micro-form result row 2350, where the form label and
the control list give row 2310 opposite signs.

Identifier lengths: ЄДРПОУ eight digits, РНОКПП ten digits, National Bank of
Ukraine reporting specification,
https://bank.gov.ua/files/Taxonomy/Tekhnichni_Umovy_Bank.pdf
No official publication of the check digit calculations was found.

Month names: Unicode CLDR 49.1 (nominative, genitive); locative as used in
National Bank of Ukraine inflation reports. Numbers: CLDR 49.1. Dates in words:
Cabinet of Ministers resolution 55 of 2018.
"""

from __future__ import annotations

import re

from stdnum.ua import edrpou, rntrc

from ..locales import Locale, month_table
from ..model import Relation, Status
from . import Form, Pack, Verdict, ua_forms
from .common import check_iban, compact, unconfirmed, units


def check_company_id(value: str) -> Verdict:
    number = compact(value)
    if not re.fullmatch(r"\d{8}", number):
        return Verdict(Status.FAIL, "format", f"an ЄДРПОУ code has eight digits: {value!r}")
    return unconfirmed(edrpou.is_valid(number), "ЄДРПОУ")


def check_tax_id(value: str) -> Verdict:
    """ЄДРПОУ of a company or РНОКПП of a person."""
    number = compact(value)
    if re.fullmatch(r"\d{8}", number):
        return unconfirmed(edrpou.is_valid(number), "ЄДРПОУ")
    if re.fullmatch(r"\d{10}", number):
        return unconfirmed(rntrc.is_valid(number), "РНОКПП")
    if re.fullmatch(r"\d{6,12}", number):
        return Verdict(Status.UNKNOWN, "no_rule", "the structure of this number is not known")
    return Verdict(Status.FAIL, "format", f"6 to 12 digits expected: {value!r}")


LOCALE = Locale(
    decimal=",",
    groups=(" ",),
    ambiguous_groups=(".",),
    months=month_table(
        "січень лютий березень квітень травень червень липень серпень вересень жовтень "
        "листопад грудень",
        "січня лютого березня квітня травня червня липня серпня вересня жовтня листопада грудня",
        "січні лютому березні квітні травні червні липні серпні вересні жовтні листопаді грудні",
    ),
    date_patterns=(re.compile(r"(?P<d>\d{1,2}) (?P<m>[^\W\d_]+) (?P<y>\d{4})(?: ?(?:року|р\.))?"),),
)


def _form(relations: tuple[Relation, ...], exclusive: tuple[tuple[str, str], ...] = ()) -> Form:
    return Form(
        source="State Statistics Service of Ukraine, statement templates, control formulas",
        relations=relations,
        valid_from="2024-03-31",
        exclusive=exclusive,
    )


PACK = Pack(
    code="UA",
    locale=LOCALE,
    identifiers={"company_id": check_company_id, "tax_id": check_tax_id, "iban": check_iban},
    forms={
        "ua.psbo1.balance_sheet": _form(ua_forms.BALANCE),
        "ua.psbo1.income_statement": _form(ua_forms.INCOME, ua_forms.PROFIT_LOSS),
        "ua.psbo25_small.balance_sheet": _form(ua_forms.BALANCE_SMALL),
        "ua.psbo25_small.income_statement": _form(ua_forms.INCOME_SMALL),
        "ua.psbo25_micro.balance_sheet": _form(ua_forms.BALANCE_MICRO),
        "ua.psbo25_micro.income_statement": _form(ua_forms.INCOME_MICRO),
    },
    units=units(
        r"Одиниця виміру",
        (r"(?:тис\.?\s*грн|тисяч(?:ах)?\s+гривень)", 1000),
        (r"(?:грн|гривнях)(?!\w)", 1),
    ),
)
