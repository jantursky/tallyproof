"""Germany.

Sources, all read on 2026-12-30.

No statement sums are shipped. HGB sections 266 and 275 list the items without
arithmetic (https://www.gesetze-im-internet.de/hgb/__266.html). The official
E-Bilanz taxonomy does define calculations, but for tax filing concepts, and its
reuse terms were not checked (see TODO.md). Declare sums in ``relations``.

IdNr check digit: ELSTER, "Prüfung der Steuer- und Steueridentifikationsnummer",
2026-11-16,
https://download.elster.de/download/schnittstellen/Pruefung_der_Steuer_und_Steueridentifikatsnummer.pdf

USt-IdNr: "DE" and nine digits, Bundeszentralamt für Steuern,
https://www.bzst.de/SharedDocs/Downloads/DE/Merkblaetter/ust_idnr_aufbau.pdf?__blob=publicationFile&v=8
No official publication of its check digit was found.

Month names: Amtliches Regelwerk der deutschen Rechtschreibung, 2024 (including
Jänner and Feber), and Unicode CLDR 49.1. Numbers: CLDR 49.1, ``de``.
"""

from __future__ import annotations

import re

from stdnum.de import idnr, vat

from ..locales import Locale, month_table
from ..model import Status
from . import Pack, Verdict
from .common import check_iban, compact, unconfirmed, units


def check_vat_id(value: str) -> Verdict:
    number = compact(value)
    if not re.fullmatch(r"DE\d{9}", number):
        return Verdict(Status.FAIL, "format", f"a USt-IdNr is DE and nine digits: {value!r}")
    return unconfirmed(vat.is_valid(number), "USt-IdNr")


def check_tax_id(value: str) -> Verdict:
    """An IdNr can be confirmed. A Steuernummer can have the same length, so never fail."""
    number = compact(value)  # a slash marks a Steuernummer, so it is kept
    if re.fullmatch(r"\d{11}", number) and idnr.is_valid(number):
        return Verdict(Status.PASS, "checksum_ok", "valid IdNr check digit; not looked up")
    return Verdict(
        Status.UNKNOWN,
        "no_rule",
        "not a valid IdNr; Steuernummer check digits differ by state and are not implemented",
    )


LOCALE = Locale(
    decimal=",",
    groups=(".", " "),
    months={
        **month_table(
            "Januar Februar März April Mai Juni Juli August September Oktober November Dezember"
        ),
        "jänner": 1,
        "feber": 2,
    },
)

PACK = Pack(
    code="DE",
    locale=LOCALE,
    identifiers={"tax_id": check_tax_id, "vat_id": check_vat_id, "iban": check_iban},
    units=units(
        r"Angaben|Beträge|Werte|Zahlen",
        (r"in\s+(?:TEUR|T€|Tausend\s+(?:Euro|EUR|€)|(?:Euro|EUR|€)\s+Tausend)(?!\w)", 1000),
        (r"in\s+(?:(?:Mio\.?|Millionen)\s*(?:Euro|EUR|€)|(?:Euro|EUR|€)\s+Mio)(?!\w)", 1000000),
        (r"in\s+(?:Euro|EUR|€)(?!\w)(?!\s*(?:Mio|Mill|Tsd|Tausend|Mrd))", 1),
    ),
)
