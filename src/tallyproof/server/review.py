"""Current state of a document: the upload plus the review actions, checked again."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Literal

from pydantic import BaseModel

from ..document import Document
from ..engine import verify
from ..model import CheckResult, ExtractedField, Extraction, FieldType, Status
from .store import Event

ReviewState = Literal["open", "confirmed", "corrected"]


class ReviewedField(BaseModel):
    name: str
    type: FieldType
    value: str
    model_value: str
    """What the extractor proposed. It never changes."""
    page: int | None
    status: Status
    """Result of the checks. A human confirmation does not change it."""
    review: ReviewState
    reviewer: str | None


class PageSize(BaseModel):
    width: float
    height: float


class DocumentView(BaseModel):
    id: int
    name: str
    created_at: str
    country: str
    status: Status
    unit: int | None
    pages: list[PageSize]
    fields: list[ReviewedField]
    results: list[CheckResult]


def same_value(field: ExtractedField, other: str) -> bool:
    """Whether ``other`` states the same value, such as ``585.0`` for ``585``."""
    if str(field.value) == other:
        return True
    if field.type != "amount":
        return False
    try:
        return Decimal(str(field.value)) == Decimal(other)
    except InvalidOperation:
        return False


def current_extraction(original: Extraction, events: list[Event]) -> Extraction:
    """The uploaded extraction with every correction applied.

    A corrected value loses the printed text the extractor reported, because that
    text belonged to the old value. A value corrected back to what the model
    proposed gets its text back, so that no check of it can disappear.
    """
    values: dict[str, str] = {
        e.field: e.new
        for e in events
        if e.action == "correct" and e.field is not None and e.new is not None
    }
    fields = tuple(
        ExtractedField(name=f.name, type=f.type, value=values[f.name], page=f.page)
        if f.name in values and not same_value(f, values[f.name])
        else f
        for f in original.fields
    )
    return original.model_copy(update={"fields": fields})


def view(
    document_id: int,
    name: str,
    created_at: str,
    original: Extraction,
    events: list[Event],
    document: Document,
    pages: list[PageSize],
) -> DocumentView:
    extraction = current_extraction(original, events)
    report = verify(extraction, document)
    proposed = {f.name: str(f.value) for f in original.fields}
    latest = {e.field: e for e in events if e.field is not None}
    statuses = {f.name: f.status for f in report.fields}
    # Confirming a corrected value must not take over the authorship of the correction.
    correctors = {e.field: e.reviewer for e in events if e.action == "correct"}

    fields = []
    for item in extraction.fields:
        event = latest.get(item.name)
        state: ReviewState = "open"
        if event is not None:
            state = "corrected" if str(item.value) != proposed[item.name] else "confirmed"
        fields.append(
            ReviewedField(
                name=item.name,
                type=item.type,
                value=str(item.value),
                model_value=proposed[item.name],
                page=item.page,
                status=statuses[item.name],
                review=state,
                reviewer=correctors[item.name]
                if state == "corrected"
                else (event.reviewer if event else None),
            )
        )
    return DocumentView(
        id=document_id,
        name=name,
        created_at=created_at,
        country=original.country,
        status=report.status,
        unit=report.unit,
        pages=pages,
        fields=fields,
        results=list(report.results),
    )
