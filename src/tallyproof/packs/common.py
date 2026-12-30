"""Identifier checks shared by packs."""

from __future__ import annotations

import re

from stdnum import iban

from ..model import Status
from . import Verdict


def check_iban(value: str) -> Verdict:
    """Country code, length, structure and ISO 7064 MOD 97-10 check digits.

    National account check digits inside the IBAN are not checked.
    Algorithm: European Committee for Banking Standards, EBS204 V3.2 (August
    2003, no end date stated), still referenced by the Czech National Bank,
    https://www.cnb.cz/export/sites/cnb/cs/platebni-styk/.galleries/iban/download/EBS204.pdf
    Lengths and structures per country come from python-stdnum, whose table is
    generated from the SWIFT IBAN Registry.
    """
    if iban.is_valid(value, check_country=False):
        return Verdict(
            Status.PASS,
            "checksum_ok",
            "valid IBAN structure and check digits; existence is not checked",
        )
    return Verdict(Status.FAIL, "checksum_failed", f"{value!r} is not a valid IBAN")


def units(lead: str, *phrases: tuple[str, int]) -> tuple[tuple[re.Pattern[str], int], ...]:
    """Unit patterns that need a lead-in such as "data in", or a line of their own.

    A currency word in running text or a column heading says nothing certain.
    """
    return tuple(
        (re.compile(rf"(?:(?<!\w)(?:{lead})\s*:?\s*|^\s*\(?)(?:{phrase})", re.I | re.M), times)
        for phrase, times in phrases
    )


def compact(value: str) -> str:
    return re.sub(r"[\s-]", "", value).upper()


def unconfirmed(valid: bool, what: str) -> Verdict:
    """A check-digit test without an official publication is reported, never decided."""
    outcome = "passes" if valid else "does not pass"
    return Verdict(
        Status.UNKNOWN,
        "rule_unverified",
        f"the {what} {outcome} the python-stdnum check digit test, "
        "which no official publication was found to confirm",
    )
