"""The position check: is an amount printed in the row and column its name says?"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from .document import Document, Span
from .grid import inside
from .layout import Headers, Table, Target, build, targets
from .locales import ParseError, parse_canonical
from .model import Box, CheckResult, Evidence, ExtractedField, Extraction, Status
from .packs import Pack
from .source import find_amount
from .text import normalize


@dataclass(frozen=True)
class _Place:
    """One printed occurrence of a value, judged against the expected cell."""

    row: bool | None
    """In the expected row, in another one, or it cannot be told."""
    column: bool | None
    evidence: tuple[Evidence, ...]
    reliable: bool


def check_positions(extraction: Extraction, pack: Pack, document: Document) -> list[CheckResult]:
    """One result for every amount named ``<row>.<column>``."""
    named = [
        (item, *item.name.rpartition(".")[::2])
        for item in extraction.fields
        if item.type == "amount" and "." in item.name
    ]
    if not named:
        return []
    wanted = targets(sorted({row for _, row, _ in named}), extraction.rows)
    tables = _tables(extraction, pack, document, wanted, [column for _, _, column in named])
    return [
        _check(item, wanted[row], column, pack, document, _of(extraction, pack, row, tables))
        for item, row, column in named
    ]


def _tables(
    extraction: Extraction,
    pack: Pack,
    document: Document,
    wanted: dict[str, Target],
    extracted: Sequence[str],
) -> list[Table]:
    # Every row of a known form helps to find the column of row numbers on a page
    # from which only a few rows were extracted.
    form = pack.forms.get(extraction.form or "")
    rows = {
        row
        for relation in (form.relations if form else ())
        for row in (relation.total, *relation.plus, *relation.minus)
    }
    wanted = targets(sorted(rows - set(wanted)), extraction.rows) | wanted
    headers = Headers(
        pack.locale,
        extraction.period,
        extraction.columns,
        _column_keys(extraction, extracted),
        dict(pack.headers),
    )
    return build(document, wanted, headers)


def blank_cells(
    extraction: Extraction, pack: Pack, document: Document, names: Sequence[str]
) -> dict[str, Evidence]:
    """Which of these amounts have a cell that is drawn on the page and left empty.

    The form has to name the table, the row has to be there exactly once, and the
    rules and headers have to show where the cell is. Anything less is not blank.
    """
    form = pack.forms.get(extraction.form or "")
    if form is None or not names:
        return {}
    split = [(name, *name.rpartition(".")[::2]) for name in names]
    wanted = targets(sorted({row for _, row, _ in split}), extraction.rows)
    tables = _tables(extraction, pack, document, wanted, [column for _, _, column in split])
    found = {}
    for name, row, column in split:
        if row.partition(".")[0] not in form.tables:
            continue
        rows = [
            (table, line)
            for table in _of(extraction, pack, row, tables, strict=True)
            for line in _rows(table, wanted[row])
        ]
        if len(rows) != 1:
            continue
        table, line = rows[0]
        if line not in table.ruled or not table.page.reliable:
            continue
        cells = [cell for cell in table.ruled[line][1] if cell.key == column]
        if cells and all(cell.empty for cell in cells):
            x0, top, x1, bottom = cells[0].rect
            box = Box(x0=x0, top=top, x1=x1, bottom=bottom)
            found[name] = Evidence(page=table.page.number, text="", box=box, role="value")
    return found


def _of(
    extraction: Extraction, pack: Pack, row: str, tables: Sequence[Table], *, strict: bool = False
) -> list[Table]:
    """The pages headed by the title of the table a row belongs to, if the form says."""
    form = pack.forms.get(extraction.form or "")
    title = form.tables.get(row.partition(".")[0]) if form else None
    # A form without titles, or a document that does not print them, narrows nothing.
    if title is None:
        return list(tables)
    titled = [
        table
        for table in tables
        if any(normalize(c.text).casefold() == title for line in table.lines[:6] for c in line)
    ]
    return titled if titled or strict else list(tables)


def _column_keys(extraction: Extraction, extracted: Sequence[str]) -> tuple[str, ...]:
    """Every column a header may name, also one from which nothing was extracted."""
    keys = {*extracted, *extraction.columns}
    if extraction.period:
        keys.add("current")
        if extraction.period.previous_end:
            keys.add("previous")
    return tuple(sorted(keys))


def _check(
    item: ExtractedField,
    target: Target,
    column: str,
    pack: Pack,
    document: Document,
    tables: Sequence[Table],
) -> CheckResult:
    def result(
        status: Status, reason: str, message: str, evidence: Sequence[Evidence] = ()
    ) -> CheckResult:
        return CheckResult(
            check="position",
            status=status,
            reason=reason,
            message=message,
            fields=(item.name,),
            evidence=tuple(evidence),
        )

    if target.number is None and target.label is None:
        return result(Status.UNKNOWN, "row_not_named", "no row number or label to look for")
    try:
        found, _ = find_amount(document, parse_canonical(item.value), pack.locale)
    except ParseError as error:
        return result(Status.UNKNOWN, error.reason, str(error))
    on_page = [e for e in found if e.page == item.page]
    pages = {t.page.number: t for t in tables}
    found = [e for e in found if e.page in pages]
    on_page = [e for e in on_page if e.page in pages]
    considered = [pages[item.page]] if item.page in pages else list(tables)
    rows = [(t, line) for t in considered for line in _rows(t, target)]

    places = [
        place
        for evidence in (on_page or found)
        if (place := _place(pages[evidence.page], evidence, target, column, rows)) is not None
    ]
    if not places:
        return result(Status.UNKNOWN, "not_located", "the value was not found in a table")

    for place in places:
        if place.row and place.column:
            if len(rows) > 1:
                return result(
                    Status.UNKNOWN,
                    "row_repeated",
                    "more than one row answers to this number or label",
                    place.evidence,
                )
            return result(Status.PASS, "in_place", "printed in its row and column", place.evidence)
    if not rows:
        return result(Status.UNKNOWN, "row_not_found", "the expected row was not found")
    elsewhere = [p for p in places if p.reliable and (p.row is False or p.column is False)]
    if len(elsewhere) == len(places):
        first = places[0]
        what = "row" if first.row is False else "column"
        return result(Status.FAIL, f"other_{what}", f"printed in another {what}", first.evidence)
    return result(
        Status.UNKNOWN,
        "layout_unclear",
        "the row or the column of the value cannot be determined",
        places[0].evidence,
    )


def _labelled(table: Table, line: int, label: str) -> bool:
    return normalize(label).casefold() in table.label_lines(line)


def _rows(table: Table, target: Target) -> list[int]:
    """Lines of the page that are the expected row."""
    if target.number is None:
        assert target.label is not None
        return [
            line
            for line in range(len(table.lines))
            if table._amounts(line) and _labelled(table, line, target.label)
        ]
    found = [line for line, word in table.anchors.items() if _same(word.text, target.number)]
    if target.label is not None:
        found = [line for line in found if _labelled(table, line, target.label)]
    return found


def _same(printed: str, wanted: str) -> bool:
    printed = printed.rstrip(".")
    if printed == wanted:
        return True
    return wanted.isdecimal() and int(printed) == int(wanted)


def _place(
    table: Table, value: Evidence, target: Target, column: str, rows: Sequence[tuple[Table, int]]
) -> _Place | None:
    if value.box is None or value.start is None:
        return None
    line = table.line_of(value.start)
    anchor = table.anchors.get(line)
    if anchor is not None and anchor.start == value.start:
        return None  # this is the row number itself
    row_line = table.row_line(line)
    x, y = (value.box.x0 + value.box.x1) / 2, (value.box.top + value.box.bottom) / 2
    cell = None
    if table.ruled:
        # The drawn lines say which row this is, whatever the text lines suggest.
        row_line = -1
        for number, ((top, bottom), cells) in table.ruled.items():
            if top <= y <= bottom:
                row_line = number
                cell = next((c for c in cells if inside(c.rect, x, y)), None)
    evidence = [value.model_copy(update={"role": "value"})]

    in_row: bool | None = None
    if any(t is table and found == row_line for t, found in rows):
        in_row = True
    elif target.number is not None:
        # Another number on the line is another row. No number says nothing.
        word = table.anchors.get(row_line)
        if word is not None and not _same(word.text, target.number):
            in_row = False
    elif rows and table.label_lines(line) and table.column_at(value.box.x0, value.box.x1):
        in_row = False
    for owner, found in rows[:1]:
        evidence.append(_row_evidence(owner, found))

    at = cell if table.ruled else table.column_at(value.box.x0, value.box.x1)
    in_column: bool | None = None
    if at is not None and at.key is not None:
        in_column = at.key == column
    columns = (
        [c for _, cells in table.ruled.values() for c in cells] if table.ruled else table.columns
    )
    header: tuple[Span, ...] = next((c.header for c in columns if c.key == column), ())
    if header:
        evidence.append(table.page.evidence(header[-1:]).model_copy(update={"role": "header"}))
    return _Place(in_row, in_column, tuple(evidence), table.page.reliable)


def _row_evidence(table: Table, line: int) -> Evidence:
    anchor = table.anchors.get(line)
    spans = [anchor] if anchor else table.lines[line][:1]
    return table.page.evidence(spans).model_copy(update={"role": "row"})
