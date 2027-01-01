"""Ruled tables: rows and cells as the lines drawn on the page bound them."""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from itertools import pairwise

from .document import Page, Rect, Span
from .text import normalize

_SNAP = 1.5
"""Points within which two ruling lines, or a line and its end, are one."""

SUB_COLUMNS = ("gross", "correction")

_TAIL = re.compile(r"(?: netto)?(?: \d)?$")
"""What a form prints under the period in the same cell: "Netto 2", or a column number."""


@dataclass(frozen=True)
class Cell:
    rect: Rect
    key: str | None
    header: tuple[Span, ...]
    empty: bool


def _across(page: Page, x: float) -> list[float]:
    """Heights of the horizontal rules that pass through ``x``."""
    return sorted(t for x0, t, x1, b in page.rules if b - t <= _SNAP and x0 - _SNAP <= x <= x1)


def _upright(page: Page, y: float) -> list[float]:
    """Places of the vertical rules that pass through ``y``."""
    found: list[float] = []
    for x0, top, x1, bottom in sorted(page.rules):
        if x1 - x0 <= _SNAP and top <= y <= bottom and (not found or x0 - found[-1] > _SNAP):
            found.append(x0)
    return found


def band(page: Page, number: Span) -> tuple[float, float] | None:
    """Top and bottom of the ruled row that holds a row number."""
    assert number.box
    x = (number.box.x0 + number.box.x1) / 2
    y = (number.box.top + number.box.bottom) / 2
    rules = _across(page, x)
    above = [r for r in rules if r <= y]
    below = [r for r in rules if r > y]
    return (above[-1], below[0]) if above and below else None


def inside(rect: Rect, x: float, y: float) -> bool:
    return rect[0] <= x <= rect[2] and rect[1] <= y <= rect[3]


def _header_cells(
    page: Page, words: Sequence[Span], rows: Sequence[tuple[float, float]]
) -> list[tuple[Rect, list[Span]]]:
    """Words outside the rows, joined when the same rules enclose them."""
    found: dict[Rect, list[Span]] = {}
    for word in words:
        box = word.box
        if box is None:
            continue
        x, y = (box.x0 + box.x1) / 2, (box.top + box.bottom) / 2
        if any(top < y < bottom for top, bottom in rows):
            continue
        across, upright = _across(page, x), _upright(page, y)
        left = [v for v in upright if v <= x]
        right = [v for v in upright if v > x]
        above = [r for r in across if r <= y]
        below = [r for r in across if r > y]
        if left and right and above and below:
            found.setdefault((left[-1], above[-1], right[0], below[0]), []).append(word)
    return list(found.items())


def read(
    page: Page,
    words: Sequence[Span],
    numbers: Mapping[int, Span],
    key_of: Callable[[str], str | None],
    subs: Mapping[str, str],
) -> dict[int, tuple[tuple[float, float], list[Cell]]]:
    """For each ruled row, by the line of its number: its height and its cells.

    ``key_of`` names the period a header stands for, ``subs`` maps the headers of
    gross and correction columns. An empty result means the table is not ruled,
    or that no header was understood.
    """
    bands = {}
    for line, number in numbers.items():
        found = band(page, number)
        if found:
            bands[line] = found
    if not bands:
        return {}
    headers = _header_cells(page, words, list(bands.values()))
    texts = [
        (rect, " ".join(normalize(w.text) for w in spans).casefold(), tuple(spans))
        for rect, spans in headers
    ]
    rows = {}
    understood = False
    for line, (top, bottom) in bands.items():
        number = numbers[line]
        assert number.box
        start = number.box.x1
        width = max((v for _, v in _spread(page, start)), default=start)
        splits = [top, bottom]
        for x0, t, x1, b in page.rules:
            if (
                b - t <= _SNAP
                and top + _SNAP < t < bottom - _SNAP
                and x0 >= start - _SNAP
                and x1 <= width + _SNAP
                and all(abs(t - s) > _SNAP for s in splits)
            ):
                splits.append(t)
        splits.sort()
        tiers = list(pairwise(splits))
        cells = []
        for tier, (upper, lower) in enumerate(tiers):
            edges = [v for v in _upright(page, (upper + lower) / 2) if v >= start - _SNAP]
            for left, right in pairwise(edges):
                rect = (left, upper, right, lower)
                middle = (left + right) / 2
                above = [
                    (r, t, s) for r, t, s in texts if r[0] <= middle <= r[2] and r[1] < top - _SNAP
                ]
                named = [(r[1], key_of(t) or key_of(_TAIL.sub("", t)), s) for r, t, s in above]
                periods = [(y, k, s) for y, k, s in named if k]
                key: str | None = None
                header: tuple[Span, ...] = ()
                # The nearest header counts: a second table on the page has its own.
                nearest = max((y for y, _, _ in periods), default=0.0)
                closest = [(k, s) for y, k, s in periods if y == nearest]
                kinds = sorted(
                    (r[1], subs[t], s) for r, t, s in above if t in subs and r[1] >= nearest
                )
                if len({k for k, _ in closest}) == 1:
                    key, header = closest[0]
                    if kinds:
                        # Gross stands over correction, in the header and in the row.
                        if len(kinds) == len(tiers) and key == "current":
                            key, header = kinds[tier][1], kinds[tier][2]
                        else:
                            key, header = None, ()
                understood |= key is not None
                empty = not any(
                    inside(rect, (w.box.x0 + w.box.x1) / 2, (w.box.top + w.box.bottom) / 2)
                    for w in words
                    if w.box
                ) and not any(
                    inside(rect, (d[0] + d[2]) / 2, (d[1] + d[3]) / 2) for d in page.drawn
                )
                cells.append(Cell(rect, key, header or (), empty))
        rows[line] = ((top, bottom), cells)
    return rows if understood else {}


def _spread(page: Page, start: float) -> list[tuple[float, float]]:
    return [(x0, x1) for x0, _, x1, _ in page.rules if x1 >= start]
