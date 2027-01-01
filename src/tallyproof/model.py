"""Data model shared by the core, the country packs and the command line."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr, model_validator


class Status(StrEnum):
    PASS = "pass"
    FAIL = "fail"
    UNKNOWN = "unknown"


def combine(statuses: Iterable[Status]) -> Status:
    """Any fail wins, then any unknown. Nothing checked is unknown, never pass."""
    seen = set(statuses)
    if Status.FAIL in seen:
        return Status.FAIL
    if Status.UNKNOWN in seen or not seen:
        return Status.UNKNOWN
    return Status.PASS


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Box(_Model):
    """Rectangle in PDF points, origin at the top left of the page."""

    x0: float
    top: float
    x1: float
    bottom: float


class Evidence(_Model):
    page: int
    text: str
    box: Box | None = None
    start: int | None = None
    """Character offset of ``text`` in the page text."""
    end: int | None = None
    role: Literal["value", "row", "header"] | None = None
    """Which part of a table cell this is, for the position check."""


class CheckResult(_Model):
    check: str
    status: Status
    reason: str
    """Stable machine readable code."""
    message: str
    fields: tuple[str, ...] = ()
    evidence: tuple[Evidence, ...] = ()


FieldType = Literal["amount", "date", "text", "company_id", "tax_id", "vat_id", "iban"]


class ExtractedField(_Model):
    """One value proposed by an extractor.

    ``value`` is canonical: ``-1234.56`` for amounts, ``2025-12-31`` for dates.
    Floats are rejected so that no amount is ever rounded on the way in.
    ``text`` is the value as printed, when the extractor reports it.
    """

    name: str = Field(min_length=1)
    type: FieldType
    value: StrictStr | StrictInt
    text: str | None = None
    page: int | None = Field(default=None, ge=1)

    @model_validator(mode="after")
    def _not_blank(self) -> ExtractedField:
        if not str(self.value).strip(" -\t\n"):
            raise ValueError("a value cannot be blank")
        return self


class Relation(_Model):
    """``total`` must equal the sum of ``plus`` minus the sum of ``minus``."""

    total: str
    plus: tuple[str, ...] = ()
    minus: tuple[str, ...] = ()
    label: str = ""
    columns: tuple[str, ...] | None = None
    """Columns the sum holds in. ``None`` means every column."""

    @model_validator(mode="after")
    def _meaningful(self) -> Relation:
        terms = (*self.plus, *self.minus)
        if not terms or self.total in terms:
            raise ValueError("a relation needs terms, and its total cannot be one of them")
        return self


class Period(_Model):
    start: date | None = None
    end: date
    previous_start: date | None = None
    previous_end: date | None = None


class RowRef(_Model):
    """How a row is printed: its number, its label, or both."""

    number: str | None = Field(default=None, min_length=1, max_length=20)
    label: str | None = Field(default=None, min_length=1, max_length=300)

    @model_validator(mode="after")
    def _named(self) -> RowRef:
        if self.number is None and self.label is None:
            raise ValueError("a row needs a number or a label")
        return self


class Extraction(_Model):
    """Input of :func:`tallyproof.verify`.

    Amount fields are named ``<row>.<column>``, for example ``001.current``.
    Relations name rows, and are checked once per column.
    """

    country: str
    fields: tuple[ExtractedField, ...]
    form: str | None = None
    relations: tuple[Relation, ...] = ()
    unit: Literal[1, 1000, 1000000] | None = None
    """Declared multiplier of every amount, for example 1000 for "in thousands"."""
    tolerance: Decimal = Field(default=Decimal(0), ge=0, allow_inf_nan=False)
    """Allowed difference of a sum, in the unit the amounts are printed in."""
    period: Period | None = None
    rows: dict[str, RowRef] = Field(default_factory=dict)
    """Rows whose number is not the end of their name, for the position check."""
    columns: dict[str, str] = Field(default_factory=dict)
    """Header of a column as printed, when it is not the year or date of the period."""


class FieldReport(_Model):
    name: str
    value: str
    status: Status


class Report(_Model):
    status: Status
    unit: int | None
    fields: tuple[FieldReport, ...]
    results: tuple[CheckResult, ...]
