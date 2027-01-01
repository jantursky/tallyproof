"""Words with positions, read from a PDF, from OCR or from plain text."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from functools import partial
from io import BytesIO
from pathlib import Path
from typing import Any

from .model import Box, Evidence

# Words further apart than this share of the line height belong to different cells.
_CELL_GAP = 0.6
_MAX_PAGES = 500

Rect = tuple[float, float, float, float]
"""``x0, top, x1, bottom`` on a page."""


@dataclass(frozen=True)
class Word:
    text: str
    box: Box | None = None


@dataclass(frozen=True)
class Span:
    """A piece of a line: offsets into the page text plus position."""

    text: str
    start: int
    end: int
    box: Box | None


@dataclass
class Page:
    number: int
    lines: list[list[Word]]
    reliable: bool = True
    """False for OCR output: a value that is missing there may still be printed."""
    rules: tuple[Rect, ...] = ()
    """Horizontal and vertical lines drawn on the page."""
    drawn: tuple[Rect, ...] = ()
    """Curves and images, which may show something that is not text."""
    text: str = field(init=False)
    _offsets: list[list[int]] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        parts: list[str] = []
        self._offsets = []
        position = 0
        for line in self.lines:
            offsets = []
            for word in line:
                offsets.append(position)
                text = unicodedata.normalize("NFC", word.text)
                parts.append(text)
                position += len(text) + 1
                parts.append(" ")
            if parts:
                parts[-1] = "\n"
            self._offsets.append(offsets)
        self.text = "".join(parts)

    @property
    def readable(self) -> bool:
        return bool(self.text.strip())

    def cells(self) -> Iterable[list[Span]]:
        """Each line as spans, split wherever the horizontal gap is wide."""
        for line, offsets in zip(self.lines, self._offsets, strict=True):
            cell: list[Span] = []
            for word, start in zip(line, offsets, strict=True):
                text = unicodedata.normalize("NFC", word.text)
                span = Span(text, start, start + len(text), word.box)
                if cell and _apart(cell[-1].box, span.box):
                    yield cell
                    cell = []
                cell.append(span)
            if cell:
                yield cell

    def evidence(self, spans: Sequence[Span]) -> Evidence:
        start, end = spans[0].start, spans[-1].end
        boxes = [s.box for s in spans if s.box is not None]
        box = None
        if boxes:
            box = Box(
                x0=min(b.x0 for b in boxes),
                top=min(b.top for b in boxes),
                x1=max(b.x1 for b in boxes),
                bottom=max(b.bottom for b in boxes),
            )
        return Evidence(page=self.number, text=self.text[start:end], box=box, start=start, end=end)


def _apart(left: Box | None, right: Box | None) -> bool:
    if left is None or right is None:
        return False
    return right.x0 - left.x1 > _CELL_GAP * (left.bottom - left.top)


@dataclass
class Document:
    pages: list[Page]
    positioned: bool = False
    """Word boxes are the real places on a page, so rows and columns can be read."""
    searched: dict[object, Any] = field(default_factory=dict, repr=False, compare=False)
    """Results of searches, so that two checks do not search the pages twice."""

    @classmethod
    def from_text(cls, *pages: str) -> Document:
        """Plain text, one string per page. Two or more spaces separate cells."""
        built = []
        for number, text in enumerate(pages, start=1):
            lines = []
            for raw in text.splitlines():
                words = [
                    Word(m.group(), Box(x0=m.start(), top=0, x1=m.end(), bottom=2))
                    for m in re.finditer(r"\S+", raw)
                ]
                if words:
                    lines.append(words)
            built.append(Page(number, lines))
        return cls(built)

    @classmethod
    def from_pdf(cls, path: str | Path | BytesIO, *, ocr_language: str | None = None) -> Document:
        """Read the text layer. Pages without one use OCR only if a language is given."""
        import pdfplumber

        pages = []
        with pdfplumber.open(path) as pdf:
            if len(pdf.pages) > _MAX_PAGES:
                raise ValueError(f"more than {_MAX_PAGES} pages")
            for number, source in enumerate(pdf.pages, start=1):
                box = visible_box(source)
                visible = source.filter(partial(_visible, area=box))
                words = [
                    _shift(w, box[0], box[1])
                    for w in visible.extract_words(keep_blank_chars=False, use_text_flow=False)
                ]
                if words or ocr_language is None:
                    pages.append(
                        Page(
                            number,
                            _lines(words),
                            _trustworthy(source, visible),
                            _rects(visible.edges, box),
                            _rects([*visible.curves, *visible.images], box),
                        )
                    )
                else:
                    from .ocr import read_page

                    pages.append(Page(number, _lines(read_page(source, ocr_language)), False))
        return cls(pages, positioned=True)


def visible_box(page: Any) -> tuple[float, float, float, float]:
    """The part of a pdfplumber page a viewer shows: its crop box, as displayed.

    Returned as ``x0, top, x1, bottom`` in the coordinates of the page's words.
    pdfplumber's own ``cropbox`` is wrong for rotated pages.
    """
    raw = page.page_obj
    mx0, my0, mx1, my1 = raw.mediabox
    cx0, cy0, cx1, cy1 = raw.cropbox
    x0, y0, x1, y1 = max(cx0, mx0), max(cy0, my0), min(cx1, mx1), min(cy1, my1)
    left, top, right, bottom = {
        90: (y0 - my0, x0 - mx0, y1 - my0, x1 - mx0),
        180: (mx1 - x1, y0 - my0, mx1 - x0, y1 - my0),
        270: (my1 - y1, mx1 - x1, my1 - y0, mx1 - x0),
    }.get(raw.rotate % 360, (x0 - mx0, my1 - y1, x1 - mx0, my1 - y0))
    px, ptop = page.bbox[0], page.bbox[1]
    return left + px, top + ptop, right + px, bottom + ptop


def _rects(items: Sequence[dict[str, Any]], box: Rect) -> tuple[Rect, ...]:
    left, top = box[0], box[1]
    return tuple((i["x0"] - left, i["top"] - top, i["x1"] - left, i["bottom"] - top) for i in items)


def _shift(word: dict[str, Any], left: float, top: float) -> dict[str, Any]:
    return word | {
        "x0": word["x0"] - left,
        "x1": word["x1"] - left,
        "top": word["top"] - top,
        "bottom": word["bottom"] - top,
    }


def _visible(item: dict[str, Any], area: tuple[float, float, float, float]) -> bool:
    """Drop text a reader cannot see: off the page, tiny or white."""
    if item.get("object_type") != "char":
        return True
    left, top, right, bottom = area
    if item["x1"] <= left or item["x0"] >= right or item["bottom"] <= top or item["top"] >= bottom:
        return False
    colour = item.get("non_stroking_color")
    white = isinstance(colour, (tuple, list)) and len(colour) in (1, 3) and min(colour) >= 0.95
    return item["size"] >= 1 and not white


def _trustworthy(page: Any, visible: Any) -> bool:
    """Whether a value missing from the text layer is really missing from the page."""
    chars = visible.chars
    if len(chars) != len(page.chars):
        return False
    if any(not c["upright"] or c["text"].startswith("(cid:") for c in chars):
        return False
    area = page.width * page.height
    return not any(i["width"] * i["height"] > area / 2 for i in page.images)


def _lines(words: Sequence[dict[str, Any]]) -> list[list[Word]]:
    lines: list[list[Word]] = []
    last_middle: float | None = None
    for raw in sorted(words, key=lambda w: (w["top"] + w["bottom"], w["x0"])):
        middle = (raw["top"] + raw["bottom"]) / 2
        word = Word(
            raw["text"],
            Box(x0=raw["x0"], top=raw["top"], x1=raw["x1"], bottom=raw["bottom"]),
        )
        if last_middle is None or middle - last_middle > (raw["bottom"] - raw["top"]) / 2:
            lines.append([])
            last_middle = middle
        lines[-1].append(word)
    for line in lines:
        line.sort(key=lambda w: w.box.x0 if w.box else 0)
    return lines
