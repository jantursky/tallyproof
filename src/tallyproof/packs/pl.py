"""Poland.

Sources, all read on 2026-12-30.

Statements: Ustawa o rachunkowości, consolidated text Dz.U. 2026 poz. 522,
annexes 1, 4 and 5; current wording of the annexes applies to financial years
starting after 2023-12-31 (Dz.U. 2024 poz. 1863).
https://api.sejm.gov.pl/eli/acts/DU/2026/522/text.pdf

The balance sheet relation follows art. 3 ust. 1 pkt 29 (net assets are assets
less liabilities and equal equity). Reading "zobowiązania" as the whole of
passive item B is our interpretation, not a formula printed in the act.

NIP: ten digits, pattern from the Ministry of Finance XML type definitions,
http://crd.gov.pl/xml/schematy/dziedzinowe/mf/2022/09/13/eD/DefinicjeTypy/StrukturyDanych_v12-0E.xsd
(KRS: ten digits, same source.)

REGON: 9 or 14 digits, Dz.U. 2026 poz. 1676, in force from 2026-12-17.
No official publication of the NIP or REGON check digit calculation was found.

Month names: Unicode CLDR 49.1 (nominative, genitive); locative as used in
titles of official acts. Numbers: CLDR 49.1.
"""

from __future__ import annotations

import re

from stdnum.pl import nip, regon

from ..locales import Locale, month_table
from ..model import Relation, Status
from . import Form, Pack, Verdict, pl_forms
from .common import check_iban, compact, unconfirmed, units

_NIP = re.compile(r"[1-9](\d[1-9]|[1-9]\d)\d{7}")


def check_tax_id(value: str) -> Verdict:
    number = compact(value)
    if not _NIP.fullmatch(number):
        return Verdict(Status.FAIL, "format", f"a NIP has ten digits: {value!r}")
    return unconfirmed(nip.is_valid(number), "NIP")


def check_vat_id(value: str) -> Verdict:
    return check_tax_id(compact(value).removeprefix("PL"))


def check_company_id(value: str) -> Verdict:
    """REGON (9 or 14 digits) or KRS number (10 digits)."""
    number = compact(value)
    if not re.fullmatch(r"\d{9}|\d{10}|\d{14}", number):
        return Verdict(Status.FAIL, "format", f"neither a REGON nor a KRS number: {value!r}")
    if len(number) == 10:
        return Verdict(
            Status.UNKNOWN, "rule_unverified", "only the length of a KRS number is known"
        )
    return unconfirmed(regon.is_valid(number), "REGON")


LOCALE = Locale(
    decimal=",",
    groups=(" ",),
    ambiguous_groups=(".",),
    months=month_table(
        "styczeń luty marzec kwiecień maj czerwiec lipiec sierpień wrzesień październik "
        "listopad grudzień",
        "stycznia lutego marca kwietnia maja czerwca lipca sierpnia września października "
        "listopada grudnia",
        "styczniu lutym marcu kwietniu maju czerwcu lipcu sierpniu wrześniu październiku "
        "listopadzie grudniu",
    ),
    date_patterns=(re.compile(r"(?P<d>\d{1,2}) (?P<m>[^\W\d_]+) (?P<y>\d{4})(?: ?r\.)?"),),
)


def _form(relations: tuple[Relation, ...]) -> Form:
    return Form(
        source="Ustawa o rachunkowości, Dz.U. 2026 poz. 522",
        relations=relations,
        valid_from="2024-12-31",
    )


_BALANCE = (
    Relation(
        total="pasywa.A",
        plus=("aktywa.razem",),
        minus=("pasywa.B",),
        columns=("current", "previous"),
        label="equity = assets - liabilities",
    ),
)

PACK = Pack(
    code="PL",
    locale=LOCALE,
    identifiers={
        "company_id": check_company_id,
        "tax_id": check_tax_id,
        "vat_id": check_vat_id,
        "iban": check_iban,
    },
    forms={
        "pl.uor.balance_sheet": _form(_BALANCE),
        "pl.uor.income_by_nature": _form(pl_forms.LARGE_BY_NATURE),
        "pl.uor.income_by_function": _form(pl_forms.LARGE_BY_FUNCTION),
        "pl.uor_micro.income": _form(pl_forms.MICRO_INCOME),
        "pl.uor_small.income_by_nature": _form(pl_forms.SMALL_BY_NATURE),
        "pl.uor_small.income_by_function": _form(pl_forms.SMALL_BY_FUNCTION),
    },
    units=units(
        r"dane(?:\s+liczbowe)?|kwoty",
        (r"w\s+(?:tys\.|tysiącach)\s*(?:zł|złotych)(?!\w)", 1000),
        (r"w\s+(?:mln|milionach)\s*(?:zł|złotych)(?!\w)", 1000000),
        (r"w\s+(?:zł|złotych)(?!\w)", 1),
    ),
)
