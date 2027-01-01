"""Slovakia.

Sources, all read on 2026-12-30.

Statement forms (rows and sums), Ministry of Finance of the Slovak Republic:

* Micro units: measure MF/15464/2013-74 as amended by MF/18008/2014-74, form
  Úč MÚJ (UZMUJv14). Used from 2014-12-31, no end date found.
* Small units: measure MF/23378/2014-74 as amended, form Úč POD (UZPODv14).
  From 2015-01-01, no end date found.
* Large and public-interest units: measure MF/23377/2014-74 as amended (last by
  MF/013838/2025-74), same form. From 2015-01-01, no end date found.
  https://static.slov-lex.sk/pdf/prilohy/SK/OP/2025/25/20260101_5807145-2.pdf
* Forms and measures:
  https://www.mfsr.sk/sk/dane-cla-uctovnictvo/uctovnictvo-audit/uctovnictvo/legislativa-sr/opatrenia-oblasti-uctovnictva/uctovnictvo-podnikatelov/podvojne-uctovnictvo/

Column headers and table titles of both forms: the form templates of the Register
of financial statements, read on 2027-01-01,
https://www.registeruz.sk/cruz-public/api/sablona?id=687 (Úč MÚJ) and ``?id=699``
(Úč POD), and the statements the register renders from them.

Month names: JÚĽŠ dictionaries, https://slovnik.juls.savba.sk ; nominative and
genitive also in Unicode CLDR 49.1 (released 2026-12-23), ``sk.xml``.

Numbers: decimal comma and space between groups of three digits, JÚĽŠ Pravidlá
slovenského pravopisu, 3rd edition (2000),
https://www.juls.savba.sk/ediela/psp2000/psp.pdf ; CLDR 49.1.

IČ DPH: ``SK`` and ten digits, Financial Administration of the Slovak Republic,
2016-03-21,
https://www.financnasprava.sk/_img/pfsedit/Dokumenty_PFS/Infoservis/Aktualne_informacie/dph/2016/2016.03.21_IC_DPH_EU.pdf
"""

from __future__ import annotations

import re

from stdnum.sk import dph

from ..locales import Locale, month_table
from ..model import Status
from . import Form, Pack, Verdict, sk_forms
from .common import check_iban, compact, unconfirmed, units


def check_company_id(value: str) -> Verdict:
    """Eight digits are expected, but neither that nor a check digit is confirmed."""
    return Verdict(
        Status.UNKNOWN,
        "rule_unverified",
        "no official publication of the IČO check digit algorithm was found",
    )


def check_vat_id(value: str) -> Verdict:
    number = compact(value)
    if not re.fullmatch(r"SK[0-9]{10}", number):
        return Verdict(Status.FAIL, "format", f"IČ DPH is SK and ten digits, not {value!r}")
    return unconfirmed(dph.is_valid(number), "IČ DPH")


LOCALE = Locale(
    decimal=",",
    groups=(" ",),
    ambiguous_groups=(".",),
    months=month_table(
        "január február marec apríl máj jún júl august september október november december",
        "januára februára marca apríla mája júna júla augusta septembra októbra novembra decembra",
        "januári februári marci apríli máji júni júli auguste septembri októbri novembri decembri",
    ),
)

_MF = "Ministry of Finance of the Slovak Republic, "


def _forms(key: str, name: str, source: str, valid_from: str) -> dict[str, Form]:
    balance = getattr(sk_forms, f"{name}_BALANCE_SHEET")
    income = getattr(sk_forms, f"{name}_INCOME_STATEMENT")
    links = getattr(sk_forms, f"{name}_LINKS")
    tables = {"bs": "súvaha", "is": "výkaz ziskov a strát"}
    return {
        f"sk.{key}.{part}": Form(
            source=_MF + source, relations=relations, valid_from=valid_from, tables=tables
        )
        for part, relations in (
            ("balance_sheet", balance),
            ("income_statement", income),
            ("statements", balance + income + links),
        )
    }


PACK = Pack(
    code="SK",
    headers={
        "bežné účtovné obdobie": "current",
        "bezprostredne predchádzajúce účtovné obdobie": "previous",
        "brutto - časť 1": "gross",
        "brutto-časť 1": "gross",
        "brutto - časť1": "gross",
        "brutto-časť1": "gross",
        "korekcia - časť 2": "correction",
        "korekcia-časť 2": "correction",
        "korekcia - časť2": "correction",
        "korekcia-časť2": "correction",
    },
    locale=LOCALE,
    identifiers={"company_id": check_company_id, "vat_id": check_vat_id, "iban": check_iban},
    forms={
        **_forms("uc_muj", "MUJ", "MF/15464/2013-74, form Úč MÚJ", "2014-12-31"),
        **_forms(
            "uc_pod", "POD", "MF/23377/2014-74 and MF/23378/2014-74, form Úč POD", "2015-01-01"
        ),
    },
    units=units(
        r"uvádzajú|údaje|sumy",
        (r"v\s+(?:celých\s+)?tisícoch\s+eur", 1000),
        (r"v\s+(?:celých\s+eurách|eurocentoch)", 1),
    ),
)
