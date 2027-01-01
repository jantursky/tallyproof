import io
from collections.abc import Sequence
from typing import Any

import pytest
from pydantic import ValidationError
from reportlab.pdfgen.canvas import Canvas

from tallyproof import Document, Extraction, Report, RowRef, Status, verify
from tallyproof.bench import layouts
from tallyproof.cli import main

PASS, FAIL, UNKNOWN = Status.PASS, Status.FAIL, Status.UNKNOWN
ROWS = (("001", "Cash", "500", "600"), ("002", "Stock", "700", "800"))
YEARS = (("2025", 450), ("2024", 550))


def table(
    rows: Sequence[tuple[str, str, str, str]] = ROWS,
    header: Sequence[tuple[str, int]] = YEARS,
    extra: Sequence[tuple[int, int, str]] = (),
) -> Document:
    target = io.BytesIO()
    canvas = Canvas(target, invariant=1)
    canvas.setFont("Helvetica", 9)
    for text, x in header:
        canvas.drawRightString(x, 700, text)
    for index, (number, label, current, previous) in enumerate(rows):
        y = 670 - 20 * index
        canvas.drawString(40, y, number)
        canvas.drawString(80, y, label)
        canvas.drawRightString(450, y, current)
        canvas.drawRightString(550, y, previous)
    for x, y, text in extra:
        canvas.drawString(x, y, text)
    canvas.showPage()
    canvas.save()
    return Document.from_pdf(io.BytesIO(target.getvalue()))


def check(document: Document, values: dict[str, str], **given: Any) -> Report:
    extraction = Extraction.model_validate(
        {
            "country": "SK",
            "period": {"end": "2025-12-31", "previous_end": "2024-12-31"},
            "fields": [
                {"name": name, "type": "amount", "value": value, "page": 1}
                for name, value in values.items()
            ],
            **given,
        }
    )
    return verify(extraction, document)


def positions(report: Report) -> dict[str, tuple[Status, str]]:
    return {r.fields[0]: (r.status, r.reason) for r in report.results if r.check == "position"}


def test_a_value_in_its_cell_passes_with_the_three_boxes() -> None:
    report = check(table(), {"001.current": "500"})
    assert positions(report) == {"001.current": (PASS, "in_place")}
    (result,) = [r for r in report.results if r.check == "position"]
    assert [(e.role, e.text) for e in result.evidence] == [
        ("value", "500"),
        ("row", "001"),
        ("header", "2025"),
    ]
    assert all(e.page == 1 and e.box for e in result.evidence)


def test_swapped_rows_fail() -> None:
    report = check(table(), {"001.current": "700", "002.current": "500"})
    assert set(positions(report).values()) == {(FAIL, "other_row")}


def test_swapped_columns_fail() -> None:
    report = check(table(), {"001.current": "600", "001.previous": "500"})
    assert set(positions(report).values()) == {(FAIL, "other_column")}


def test_the_header_decides_the_column_and_not_the_order() -> None:
    reversed_years = table(header=(("2024", 450), ("2025", 550)))
    report = check(reversed_years, {"001.current": "600", "001.previous": "500"})
    assert set(positions(report).values()) == {(PASS, "in_place")}


@pytest.mark.parametrize(
    ("document", "values", "reason"),
    [
        (table(header=()), {"001.current": "500"}, "layout_unclear"),
        (table(), {"a.current": "500"}, "row_not_named"),
        (table(), {"009.current": "500"}, "row_not_found"),
        (table(), {"001.current": "900"}, "not_located"),
        (table(extra=[(40, 500, "Profit was 700 in total")]), {"001.current": "700"}, None),
        (table(extra=[(420, 750, "2024")]), {"001.current": "500"}, "layout_unclear"),
        (
            table((*ROWS, ("001", "Loans", "900", "950"))),
            {"001.current": "500", "002.current": "700"},
            "row_repeated",
        ),
    ],
)
def test_what_cannot_be_told_is_unknown(
    document: Document, values: dict[str, str], reason: str | None
) -> None:
    status, found = positions(check(document, values))[next(iter(values))]
    assert status is UNKNOWN
    assert found == (reason or "layout_unclear")


def test_rows_and_columns_can_be_named() -> None:
    document = table(header=(("Now", 450), ("Before", 550)))
    report = check(
        document,
        {"cash.current": "500", "stock.previous": "800"},
        rows={"cash": {"label": "Cash"}, "stock": {"number": "002", "label": "Stock"}},
        columns={"current": "Now", "previous": "Before"},
    )
    assert set(positions(report).values()) == {(PASS, "in_place")}


def test_a_row_needs_a_number_or_a_label() -> None:
    with pytest.raises(ValidationError):
        RowRef()


def test_an_unreliable_page_never_fails() -> None:
    document = table()
    document.pages[0].reliable = False
    report = check(document, {"001.current": "700"})
    assert positions(report)["001.current"][0] is UNKNOWN


def test_plain_text_and_switching_off_give_no_position_result() -> None:
    text = Document.from_text("2025    2024\n001    500    600")
    assert positions(check(text, {"001.current": "500"})) == {}
    extraction = Extraction.model_validate(
        {"country": "SK", "fields": [{"name": "001.current", "type": "amount", "value": "600"}]}
    )
    assert positions(verify(extraction, table(), position=False)) == {}


@pytest.mark.parametrize("name", layouts.LAYOUTS)
def test_no_layout_raises_a_false_alarm_or_misses_a_swap(name: str) -> None:
    for kind in (None, *layouts.ERRORS):
        case, pdf = layouts.make("SK", kind, name, 1)
        report = verify(case.proposed, Document.from_pdf(io.BytesIO(pdf)))
        truth = {f.name: str(f.value) for f in case.truth.fields}
        for field, (status, _) in positions(report).items():
            right = str(next(f.value for f in case.proposed.fields if f.name == field))
            assert status is not (FAIL if right == truth[field] else PASS)


def test_the_layout_suite(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["bench", "--suite", "layout", "--documents", "1"]) == 0
    assert "| note column |" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        main(["bench", "--suite", "layout", "--scan", "light"])
