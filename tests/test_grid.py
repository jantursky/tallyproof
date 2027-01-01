import io
from typing import Any

import pytest
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from tallyproof import Document, Extraction, Report, Status, verify
from tallyproof.bench import layouts

PASS, FAIL, UNKNOWN = Status.PASS, Status.FAIL, Status.UNKNOWN
# Rules of a micro balance sheet: label, row number, current, previous.
EDGES = (40, 220, 250, 400, 550)


def statement(
    rows: dict[str, tuple[str, str]], title: str = "Súvaha", curve_in: str | None = None
) -> Document:
    """A ruled table as the register prints it, with headers in words."""
    pdfmetrics.registerFont(TTFont("GridTest", str(layouts._FONT)))
    target = io.BytesIO()
    canvas = Canvas(target, invariant=1)
    canvas.setFont("GridTest", 8)
    canvas.drawString(45, 780, title)
    canvas.drawString(255, 742, "Bežné účtovné obdobie")
    canvas.drawString(255, 728, "Netto 1")
    canvas.drawString(405, 750, "Bezprostredne predchádzajúce")
    canvas.drawString(405, 740, "účtovné obdobie")
    canvas.drawString(405, 728, "Netto 2")
    heights = [760, 720]
    for index, (number, (current, previous)) in enumerate(rows.items()):
        y = 720 - 30 * (index + 1)
        heights.append(y)
        # An account code in the label must not be taken for a row number.
        canvas.drawString(45, y + 18, f"Riadok s účtom 097 a {number}0")
        canvas.drawString(228, y + 18, number)
        canvas.drawRightString(395, y + 8, current)
        canvas.drawRightString(545, y + 8, previous)
        if curve_in == number:
            canvas.bezier(330, y + 5, 340, y + 20, 350, y + 20, 360, y + 5)
    for y in heights:
        canvas.line(EDGES[0], y, EDGES[-1], y)
    for x in EDGES:
        canvas.line(x, heights[0], x, heights[-1])
    canvas.showPage()
    canvas.save()
    return Document.from_pdf(io.BytesIO(target.getvalue()))


def check(document: Document, values: dict[str, str], **given: Any) -> Report:
    extraction = Extraction.model_validate(
        {
            "country": "SK",
            "form": "sk.uc_muj.balance_sheet",
            "period": {"end": "2025-12-31", "previous_end": "2024-12-31"},
            "fields": [{"name": n, "type": "amount", "value": v} for n, v in values.items()],
            **given,
        }
    )
    return verify(extraction, document)


# Row 002 is the sum of rows 003, 004 and 009. Row 004 is printed blank.
ROWS = {"02": ("300", "30"), "03": ("100", "10"), "04": ("", ""), "09": ("200", "20")}
VALUES = {
    f"bs.{number}.{column}": value
    for number, pair in (("002", ("300", "30")), ("003", ("100", "10")), ("009", ("200", "20")))
    for column, value in zip(("current", "previous"), pair, strict=True)
}


def positions(report: Report) -> set[tuple[Status, str]]:
    return {(r.status, r.reason) for r in report.results if r.check == "position"}


def sum_of(report: Report, column: str) -> tuple[Status, str]:
    found = next(
        r
        for r in report.results
        if r.check == "sum" and r.message.startswith("A. ") and f"({column})" in r.message
    )
    return found.status, found.message


def test_headers_in_words_over_ruled_cells() -> None:
    assert positions(check(statement(ROWS), VALUES)) == {(PASS, "in_place")}


def test_swaps_fail_in_a_ruled_table() -> None:
    swapped = VALUES | {"bs.003.current": "10", "bs.003.previous": "100"}
    report = check(statement(ROWS), swapped)
    failed = {r.fields[0] for r in report.results if r.check == "position" and r.status is FAIL}
    assert failed == {"bs.003.current", "bs.003.previous"}


def test_a_printed_blank_cell_counts_as_zero_in_a_form_sum() -> None:
    status, message = sum_of(check(statement(ROWS), VALUES), "current")
    assert status is PASS
    assert "1 blank cells counted as zero" in message


def test_a_printed_value_left_out_is_not_blank() -> None:
    values = {n: v for n, v in VALUES.items() if n != "bs.003.current"}
    status, message = sum_of(check(statement(ROWS), values), "current")
    assert status is UNKNOWN
    assert "bs.003" in message


@pytest.mark.parametrize(
    "document",
    [
        statement(ROWS, title="Iná tabuľka"),
        statement(ROWS, curve_in="04"),
        statement({k: v for k, v in ROWS.items() if k != "04"}),
    ],
    ids=["another table", "something drawn in the cell", "no such row"],
)
def test_what_is_not_surely_blank_stays_unknown(document: Document) -> None:
    assert sum_of(check(document, VALUES), "current")[0] is UNKNOWN


def test_blank_cells_are_not_used_for_own_sums_or_without_position() -> None:
    own = {"total": "bs.002", "plus": ["bs.003", "bs.004", "bs.009"], "label": "own"}
    report = check(statement(ROWS), VALUES, form=None, relations=[own])
    assert {r.status for r in report.results if r.check == "sum"} == {UNKNOWN}
    extraction = Extraction.model_validate(
        {
            "country": "SK",
            "form": "sk.uc_muj.balance_sheet",
            "period": {"end": "2025-12-31"},
            "fields": [{"name": n, "type": "amount", "value": v} for n, v in VALUES.items()],
        }
    )
    off = verify(extraction, statement(ROWS), position=False)
    assert sum_of(off, "current")[0] is UNKNOWN
