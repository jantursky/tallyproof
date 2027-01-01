"""Statements drawn as real PDFs in harder layouts, to measure the position check.

The amounts are those of :mod:`tallyproof.bench.synthetic`; every one is made up.
Needs reportlab: ``pip install "tallyproof[bench]"``.
"""

from __future__ import annotations

import io
import random
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from ..document import Document
from ..engine import verify
from ..model import Extraction, RowRef, Status
from .run import Tally, score
from .synthetic import _COUNTRIES, COLUMNS, COUNTRIES, ROWS, Case, _exchange, _with, clean_case

_FONT = Path(__file__).parent / "fonts" / "DejaVuSans.ttf"
_NOTES = {"SK": "Pozn.", "CZ": "Pozn.", "PL": "Nota", "DE": "Anhang", "HU": "Megj.", "UA": "Прим."}


@dataclass(frozen=True)
class _Layout:
    notes: bool = False
    lines: str = "one"
    """``one``, or a label on two lines with the amounts ``first``, ``last`` or ``between``."""
    split: int = 0
    """Rows of the balance sheet on its first page; 0 keeps it on one page."""
    repeat: bool = True
    """Whether a continuation page prints the column headers again."""
    numbered: bool = True
    header: str = "year"
    """``year``, ``date`` or ``words``."""
    gross: bool = False
    """Gross and correction columns next to the net amount of the current year."""


LAYOUTS = {
    "plain": _Layout(),
    "note column": _Layout(notes=True),
    "two-line labels, amounts first": _Layout(lines="first"),
    "two-line labels, amounts last": _Layout(lines="last"),
    "two-line labels, amounts between": _Layout(lines="between"),
    "two pages, header repeated": _Layout(split=4),
    "two pages, no second header": _Layout(split=4, repeat=False),
    "labels without row numbers": _Layout(numbered=False),
    "column headers as dates": _Layout(header="date"),
    "column headers in words": _Layout(header="words"),
    "gross, correction and net columns": _Layout(gross=True),
}


def _pages(layout: _Layout) -> list[tuple[str, tuple[str, ...], bool]]:
    """Part, rows and whether the page has a header."""
    balance = tuple(r for r in ROWS if r.startswith("bs"))
    income = tuple(r for r in ROWS if r.startswith("is"))
    if not layout.split:
        return [("bs", balance, True), ("is", income, True)]
    return [
        ("bs", balance[: layout.split], True),
        ("bs", balance[layout.split :], layout.repeat),
        ("is", income, True),
    ]


def draw(country: str, values: dict[str, str], layout: _Layout) -> bytes:
    """The statement as a PDF that prints exactly ``values``."""
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen.canvas import Canvas

    pdfmetrics.registerFont(TTFont("TallyproofBench", str(_FONT)))
    c = _COUNTRIES[country]
    target = io.BytesIO()
    canvas: Any = Canvas(target, pagesize=A4, invariant=1)
    for part, rows, header in _pages(layout):
        canvas.setFont("TallyproofBench", 9)
        head = (
            c.balance if part == "bs" else c.income,
            values["company_name"],
            f"ID: {values['identifier']}",
            f"IBAN: {values['iban']}",
            f"{c.date_long}",
            c.unit_line,
        )
        for index, line in enumerate(head):
            canvas.drawString(40, 800 - 14 * index, line)
        y = 690.0
        if header:
            if layout.notes:
                canvas.drawString(300, y, _NOTES[country])
            headers = {
                "year": ("2025", "2024"),
                "date": (c.date_short.replace("2024", "2025"), c.date_short),
                "words": ("Current period", "Previous period"),
            }[layout.header]
            for x, text in zip((450, 550), headers, strict=True):
                canvas.drawRightString(x, y, text)
            if layout.gross:
                canvas.drawRightString(310, y, "Brutto")
                canvas.drawRightString(375, y, "Korekcia")
        y -= 26
        for row in rows:
            index = ROWS.index(row)
            label = c.labels[index]
            label_y, value_y = [y], y
            if layout.lines != "one":
                label_y = [y, y - 11]
                value_y = {"first": y, "last": y - 11, "between": y - 5.5}[layout.lines]
            if layout.numbered:
                canvas.drawString(40, y, row[-3:])
            for number, baseline in enumerate(label_y):
                text = label if number == 0 else "(x)"
                canvas.drawString(80, baseline, text)
            if layout.notes:
                canvas.drawString(306, value_y, str(1 + index))
            if layout.gross:
                net = int(values[f"{row}.current"])
                for x, extra in ((310, net + 700 + index), (375, 700 + index)):
                    canvas.drawRightString(x, value_y, f"{extra:,}".replace(",", c.group))
            for x, column in zip((450, 550), COLUMNS, strict=True):
                amount = f"{int(values[f'{row}.{column}']):,}".replace(",", c.group)
                canvas.drawRightString(x, value_y, amount)
            y -= 30
        canvas.showPage()
    canvas.save()
    return target.getvalue()


def _labels(country: str, layout: _Layout) -> dict[str, RowRef]:
    if layout.numbered:
        return {}
    labels = _COUNTRIES[country].labels
    return {row: RowRef(label=labels[i]) for i, row in enumerate(ROWS)}


def _paged(extraction: Extraction, layout: _Layout) -> Extraction:
    """The same extraction, with the page each amount is on in this layout."""
    where = {row: n for n, (_, rows, _) in enumerate(_pages(layout), start=1) for row in rows}
    fields = tuple(
        f.model_copy(update={"page": where[f.name.rpartition(".")[0]]}) if f.type == "amount" else f
        for f in extraction.fields
    )
    return extraction.model_copy(update={"fields": fields})


def _one_row(case: Case, rng: random.Random) -> Case:
    row = rng.choice(ROWS)
    return _exchange(lambda _: [(f"{row}.current", f"{row}.previous")])(case, rng)


def _other_row(case: Case, rng: random.Random) -> Case:
    row, other = rng.sample(ROWS[:3], 2)
    column = rng.choice(COLUMNS)
    values = {f.name: str(f.value) for f in case.truth.fields}
    changes = {f"{row}.{column}": values[f"{other}.{column}"]}
    return replace(case, proposed=_with(case, changes))


ERRORS: dict[str, Callable[..., Case]] = {
    "two rows swapped": _exchange(lambda rng: [("bs.001.current", "bs.002.current")]),
    "current and previous swapped on one row": _one_row,
    "current and previous swapped everywhere": _exchange(
        lambda rng: [(f"{row}.current", f"{row}.previous") for row in ROWS]
    ),
    "value of another row": _other_row,
}


def make(country: str, kind: str | None, name: str, seed: int) -> tuple[Case, bytes]:
    layout = LAYOUTS[name]
    rng = random.Random(f"{seed}/{country}/{kind}")
    case = clean_case(country, rng)
    pdf = draw(country, {f.name: str(f.value) for f in case.truth.fields}, layout)
    truth = _paged(case.truth, layout).model_copy(update={"rows": _labels(country, layout)})
    case = replace(case, truth=truth, proposed=truth, kind=kind)
    if kind is not None:
        case = ERRORS[kind](case, rng)
    return case, pdf


@dataclass
class LayoutTally:
    before: Tally
    after: Tally
    position_unknown: int = 0
    """Right amounts whose row or column the position check could not determine."""
    amounts: int = 0
    """Right amounts the position check looked at."""


def run(documents: int = 3, seed: int = 1) -> dict[str, dict[str, LayoutTally]]:
    """Tallies by layout and by planted error, without and with the position check."""
    results: dict[str, dict[str, LayoutTally]] = {"layout": {}, "kind": {}}
    for country in COUNTRIES:
        for number in range(documents):
            for name in LAYOUTS:
                for kind in (None, *ERRORS):
                    case, pdf = make(country, kind, name, seed + number)
                    document = Document.from_pdf(io.BytesIO(pdf))
                    report = verify(case.proposed, document)
                    truth = {f.name: str(f.value) for f in case.truth.fields}
                    right = {f.name for f in case.proposed.fields if str(f.value) == truth[f.name]}
                    checked = [
                        r for r in report.results if r.check == "position" and r.fields[0] in right
                    ]
                    tallies = [
                        score(case, case.proposed, verify(case.proposed, document, position=on))
                        for on in (False, True)
                    ]
                    for group, key in (("layout", name), ("kind", kind or "clean")):
                        total = results[group].setdefault(key, LayoutTally(Tally(), Tally()))
                        total.before.add(tallies[0])
                        total.after.add(tallies[1])
                        total.amounts += len(checked)
                        total.position_unknown += sum(r.status is Status.UNKNOWN for r in checked)
    return results


def _rate(part: int, whole: int) -> str:
    return f"{100 * part / whole:.1f} %" if whole else "-"


def markdown(results: dict[str, dict[str, LayoutTally]]) -> str:
    """Each pair of numbers is without and with the position check."""
    lines = []
    for title, rows in results.items():
        lines += [
            f"| {title} | errors | fail | sent to review | missed | false alarms "
            "| unknown rate | position unknown |",
            "|---" * 8 + "|",
        ]
        for key, t in rows.items():
            a, b = t.before, t.after
            cells = (
                key,
                a.errors,
                f"{a.failed} / {b.failed}",
                f"{a.unknown} / {b.unknown}",
                f"{a.missed} / {b.missed}",
                f"{a.false_alarms} / {b.false_alarms}",
                f"{_rate(a.unsure, a.correct)} / {_rate(b.unsure, b.correct)}",
                _rate(t.position_unknown, t.amounts),
            )
            lines.append("| " + " | ".join(map(str, cells)) + " |")
        lines.append("")
    return "\n".join(lines)
