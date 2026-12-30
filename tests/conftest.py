"""A made-up pack, so core tests do not depend on any country's rules."""

from __future__ import annotations

import re

import pytest
from stdnum import iban

from tallyproof import Form, Pack, Relation, Status
from tallyproof.locales import Locale, month_table
from tallyproof.packs import Verdict

MONTHS = "january february march april may june july august september october november december"


def check_iban(value: str) -> Verdict:
    if iban.is_valid(value):
        return Verdict(Status.PASS, "checksum_ok", "valid")
    return Verdict(Status.FAIL, "checksum_failed", "invalid")


@pytest.fixture
def pack() -> Pack:
    return Pack(
        code="XX",
        locale=Locale(
            decimal=",", groups=(" ",), ambiguous_groups=(".",), months=month_table(MONTHS)
        ),
        identifiers={"iban": check_iban},
        forms={
            "xx.balance": Form(
                source="made up for tests",
                valid_from="2020-01-01",
                valid_to="2030-12-31",
                relations=(
                    Relation(total="assets", plus=("liabilities", "equity"), label="balance"),
                ),
            )
        },
        units=((re.compile("in thousands"), 1000), (re.compile("in euros"), 1)),
    )
