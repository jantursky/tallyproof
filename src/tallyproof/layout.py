"""The table on a page: which row and which column an amount is printed in.

Nothing here assumes an order of columns or a form. A row is known by the number
or the label printed on it, a column by the header above it. Whatever cannot be
told apart is left open.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

from . import grid
from .document import Document, Page, Span
from .locales import Locale, ParseError, parse_date
from .model import Period, RowRef
from .text import normalize

_NUMBER = re.compile(r"-?\d[\d.,]*")
_ROW_TOKEN = re.compile(r"\d{1,4}")
_ALIGNED = 2.0
"""Points by which the edges of one column of row numbers may differ."""


@dataclass(frozen=True)
class Target:
    """What is looked for: the printed identity of a row and of each column."""

    number: str | None
    label: str | None


@dataclass(frozen=True)
class Column:
    x0: float
    x1: float
    key: str | None
    header: tuple[Span, ...] = ()


@dataclass
class Table:
    page: Page
    lines: list[list[Span]]
    """Every line of the page as cells, a cell being its words joined."""
    words: list[list[Span]]
    cells: list[tuple[int, list[Span]]]
    """Each cell as its words, with the line it is on."""
    anchors: dict[int, Span] = field(default_factory=dict)
    """Line to the row number printed on it."""
    attached: dict[int, int] = field(default_factory=dict)
    """A line of amounts to the line of its row number, when a label takes two lines."""
    columns: list[Column] = field(default_factory=list)
    ruled: dict[int, tuple[tuple[float, float], list[grid.Cell]]] = field(default_factory=dict)
    """Rows and cells bounded by drawn lines, by the line of the row number."""

    def line_of(self, start: int) -> int:
        return self.page.text.count("\n", 0, start)

    def column_at(self, x0: float, x1: float) -> Column | None:
        inside = [c for c in self.columns if x0 < c.x1 and c.x0 < x1]
        return inside[0] if len(inside) == 1 else None

    def row_line(self, line: int) -> int:
        return self.attached.get(line, line)

    def label_lines(self, line: int) -> list[str]:
        """Text of a row, alone and joined with a neighbouring line of text only."""
        own = self._label(line)
        found = [own]
        for other in (line - 1, line + 1):
            if 0 <= other < len(self.lines) and not self._amounts(other):
                extra = self._label(other)
                if extra and other not in self.anchors:
                    pair = (extra, own) if other < line else (own, extra)
                    found.append(" ".join(p for p in pair if p))
        return [t for t in found if t]

    def _label(self, line: int) -> str:
        parts = []
        for cell in self.lines[line]:
            text = normalize(cell.text)
            if any(c.isalpha() for c in text):
                parts.append(text)
        return " ".join(parts).casefold()

    def _amounts(self, line: int) -> list[Span]:
        anchor = self.anchors.get(line)
        left = anchor.box.x1 if anchor and anchor.box else 0.0
        return [
            w
            for w in self.words[line]
            if w.box and w.box.x0 >= left and w != anchor and _NUMBER.fullmatch(normalize(w.text))
        ]


def build(document: Document, targets: dict[str, Target], headers: Headers) -> list[Table]:
    """One table per page. A page without headers may continue the one before."""
    tables: list[Table] = []
    labels = {normalize(t.label).casefold() for t in targets.values() if t.label}
    for page in document.pages:
        table = _table(page, targets)
        table.columns = _columns(table, headers, labels)
        table.ruled = grid.read(
            page,
            [w for row in table.words for w in row],
            table.anchors,
            headers.period_of,
            headers.subs(),
        )
        previous = tables[-1] if tables else None
        if previous and not any(c.key for c in table.columns):
            table.columns = _continued(previous.columns, table.columns)
        tables.append(table)
    return tables


def _table(page: Page, targets: dict[str, Target]) -> Table:
    lines: list[list[Span]] = [[] for _ in page.lines]
    words: list[list[Span]] = [[] for _ in page.lines]
    cells = [(page.text.count("\n", 0, c[0].start), c) for c in page.cells()]
    for index, cell in cells:
        words[index].extend(cell)
        box = page.evidence(cell).box
        lines[index].append(Span(" ".join(s.text for s in cell), cell[0].start, cell[-1].end, box))
    table = Table(page, lines, words, cells)
    table.anchors = _anchors(words, {t.number for t in targets.values() if t.number})
    _attach(table)
    return table


def _anchors(words: Sequence[Sequence[Span]], wanted: set[str]) -> dict[int, Span]:
    """Row numbers of the page. Two tables, one above the other, have a column each."""
    tokens = [
        (line, word)
        for line, row in enumerate(words)
        for word in row
        if word.box and _ROW_TOKEN.fullmatch(word.text.rstrip("."))
    ]
    anchors = _number_column(tokens, wanted)
    while anchors:
        first, last = min(anchors), max(anchors)
        tokens = [(line, w) for line, w in tokens if line < first or line > last]
        # A further table needs two of its rows to be believed.
        more = _number_column(tokens, wanted, least=2)
        if not more or not (max(more) < first or min(more) > last):
            break
        anchors |= more
    return anchors


def _number_column(
    tokens: Sequence[tuple[int, Span]], wanted: set[str], least: int = 1
) -> dict[int, Span]:
    """The column of row numbers: the one where most of the wanted numbers line up."""

    def aligned(a: Span, b: Span) -> bool:
        assert a.box and b.box
        return abs(a.box.x0 - b.box.x0) <= _ALIGNED or abs(a.box.x1 - b.box.x1) <= _ALIGNED

    def number(word: Span) -> str:
        return word.text.rstrip(".")

    def column(same: Callable[[str], str]) -> tuple[int, list[Span]]:
        """How many wanted rows the best column holds, and a number from each such column."""
        keys = {same(n) for n in wanted if n.isdecimal()}
        best: list[tuple[int, Span]] = []
        for _, seed in tokens:
            if same(number(seed)) not in keys:
                continue
            found = {same(number(w)) for _, w in tokens if aligned(seed, w)} & keys
            best.append((len(found), seed))
        most = max((score for score, _ in best), default=0)
        return most, [seed for score, seed in best if score == most]

    # Numbers printed exactly as asked win, unless far more line up by their value:
    # an account code such as 097 in a label is not the column of rows 01, 02.
    exact = column(str)
    valued = column(lambda n: str(int(n)))
    score, seeds = valued if valued[0] > exact[0] else exact
    if score < least or any(not aligned(seeds[0], other) for other in seeds[1:]):
        return {}
    anchors: dict[int, Span] = {}
    for line, word in tokens:
        if aligned(seeds[0], word):
            anchors.setdefault(line, word)
    return anchors


def _attach(table: Table) -> None:
    """Join amounts on a line without a number to the only row next to it that has none."""
    bands = {line: grid.band(table.page, number) for line, number in table.anchors.items()}
    for line in range(len(table.lines)):
        if line in table.anchors or not table._amounts(line):
            continue
        box = table.words[line][0].box
        middle = (box.top + box.bottom) / 2 if box else 0.0
        ruled = [a for a, b in bands.items() if b and b[0] <= middle <= b[1]]
        if ruled:
            table.attached[line] = ruled[0]
            continue
        near = [
            other
            for other in (line - 1, line + 1)
            if other in table.anchors
            and not bands[other]
            and not table._amounts(other)
            and _close(table.words[min(line, other)], table.words[max(line, other)])
        ]
        if len(near) == 1:
            table.attached[line] = near[0]


def _close(upper: Sequence[Span], lower: Sequence[Span]) -> bool:
    a, b = upper[0].box, lower[0].box
    return bool(a and b) and b.top - a.bottom < a.bottom - a.top  # type: ignore[union-attr]


@dataclass(frozen=True)
class Headers:
    """What may stand above each column."""

    locale: Locale
    period: Period | None
    given: dict[str, str]
    keys: tuple[str, ...]
    words: dict[str, str] = field(default_factory=dict)
    """Headers in words that the pack knows."""

    def subs(self) -> dict[str, str]:
        return {t: k for t, k in self.words.items() if k in grid.SUB_COLUMNS}

    def period_of(self, text: str) -> str | None:
        """``current`` or ``previous`` as a header says it, extracted or not."""
        if self.words.get(text) in ("current", "previous"):
            return self.words[text]
        found = self.key_of(text)
        return found if found in ("current", "previous") else None

    def key_of(self, text: str) -> str | None:
        text = normalize(text)
        found = {
            key
            for key in self.keys
            if key in self.given and normalize(self.given[key]).casefold() == text.casefold()
        }
        known = self.words.get(text.casefold())
        if known in self.keys and known not in self.given:
            found.add(known)
        period = self.period
        dates = {
            "current": period.end if period else None,
            "previous": period.previous_end if period else None,
        }
        years = [d.year for d in dates.values() if d]
        for key, day in dates.items():
            if day is None or key not in self.keys or key in self.given:
                continue
            if text == str(day.year) and years.count(day.year) == 1:
                found.add(key)
                continue
            try:
                if parse_date(text, self.locale) == day:
                    found.add(key)
            except ParseError:
                pass
        return found.pop() if len(found) == 1 else None


def _columns(table: Table, headers: Headers, labels: set[str]) -> list[Column]:
    """Columns of amounts right of the row numbers, each with the header above it."""
    rows = set(table.anchors) | set(table.attached)
    if not rows:
        # Without row numbers, only the lines that carry a wanted label are rows.
        rows = {
            line
            for line in range(len(table.lines))
            if table._amounts(line) and labels & set(table.label_lines(line))
        }
    spans: list[tuple[float, float]] = []
    for line in rows:
        for word in table._amounts(line):
            assert word.box
            spans.append((word.box.x0, word.box.x1))
    merged: list[tuple[float, float]] = []
    for x0, x1 in sorted(_grouped(table, rows) or spans):
        if merged and x0 < merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], x1))
        else:
            merged.append((x0, x1))

    claims: list[list[tuple[str, Span]]] = [[] for _ in merged]
    top = min(rows, default=0)
    for line, cells in enumerate(table.lines):
        if line in rows:
            continue
        for cell in cells:
            key = headers.key_of(cell.text)
            if key is None or cell.box is None:
                continue
            under = [
                i for i, (x0, x1) in enumerate(merged) if cell.box.x0 < x1 and x0 < cell.box.x1
            ]
            if len(under) == 1:
                claims[under[0]].append((key, cell))
            elif under and line < top:
                for index in under:
                    claims[index].append(("?", cell))

    columns = []
    for (x0, x1), claim in zip(merged, claims, strict=True):
        keys = {key for key, _ in claim}
        key = keys.pop() if len(keys) == 1 else None
        if key == "?":
            key = None
        columns.append(Column(x0, x1, key, tuple(c for _, c in claim) if key else ()))

    used = [c.key for c in columns if c.key]
    first = next((i for i, c in enumerate(columns) if c.key), len(columns))
    # Two columns with one header, or an unexplained column among the headed ones,
    # such as gross and correction next to net: the table is not understood.
    if len(used) != len(set(used)) or any(c.key is None for c in columns[first:]):
        return [Column(c.x0, c.x1, None) for c in columns]
    return columns


def _grouped(table: Table, rows: set[int]) -> list[tuple[float, float]]:
    """Extents of whole amounts, so that ``1 234 567`` is one and not three."""
    spans = []
    numbers = {line: set(table._amounts(line)) for line in rows}
    for line, cell in table.cells:
        run = [w for w in cell if w in numbers.get(line, ())]
        if run and run[0].box and run[-1].box:
            spans.append((run[0].box.x0, run[-1].box.x1))
    return spans


def _continued(before: Sequence[Column], here: Sequence[Column]) -> list[Column]:
    """Headers of the previous page, if every headed column lines up with one here."""
    headed = [c for c in before if c.key]
    columns = []
    for column in here:
        match = [c for c in headed if abs(c.x1 - column.x1) <= _ALIGNED]
        columns.append(
            Column(column.x0, column.x1, match[0].key if len(match) == 1 else None)
            if match
            else Column(column.x0, column.x1, None)
        )
    keys = [c.key for c in columns if c.key]
    first = next((i for i, c in enumerate(columns) if c.key), len(columns))
    complete = sorted(keys) == sorted(c.key for c in headed if c.key)
    if not complete or any(c.key is None for c in columns[first:]):
        return list(here)
    return columns


def targets(rows: Sequence[str], given: dict[str, RowRef]) -> dict[str, Target]:
    """A row given by the extraction, or else the number its name ends with."""
    found = {}
    for row in rows:
        ref = given.get(row)
        if ref:
            found[row] = Target(ref.number, ref.label)
        else:
            tail = row.rpartition(".")[2]
            found[row] = Target(tail if tail.isdecimal() else None, None)
    return found
