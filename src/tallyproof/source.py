"""Find extracted values in the document."""

from __future__ import annotations

import re
from collections.abc import Callable, Iterator, Sequence
from datetime import date
from decimal import Decimal

from .document import Document, Page, Span
from .locales import DATE_PATTERN, ISO_PATTERN, Locale, ParseError, parse_amount, parse_date
from .model import Evidence
from .text import normalize

_NUMBER = re.compile(r"-?\d[\d.,]*")
_GROUP = re.compile(r"\d{3}([.,]\d+)?")
# A neighbour like this may belong to the number: a sign, a bracket or more digits.
_SIGN = re.compile(r"[-()+]+")
_ENGLISH = re.compile(r"-?\d{1,3}(,\d{3})+(\.\d+)?")


def _each_page(document: Document) -> Iterator[Page]:
    yield from (page for page in document.pages if page.readable)


def _cells(page: Page) -> Iterator[list[tuple[str, Span]]]:
    """Cells with dashes and compatibility characters unified."""
    for cell in page.cells():
        yield [(normalize(span.text), span) for span in cell]


def _number_runs(cell: Sequence[tuple[str, Span]]) -> Iterator[tuple[int, int]]:
    """Index ranges of words that may form one amount such as ``1 234 567,00``."""
    first: int | None = None
    for index, (text, _) in enumerate(cell):
        if (
            first is not None
            and _GROUP.fullmatch(text)
            and re.fullmatch(r"-?\d{1,3}", cell[index - 1][0])
        ):
            continue
        if first is not None:
            yield first, index
        first = index if _NUMBER.fullmatch(text.rstrip(".,")) else None
    if first is not None:
        yield first, len(cell)


def _digits(text: str) -> str:
    return re.sub(r"\D", "", text).lstrip("0")


def _clings(cell: Sequence[tuple[str, Span]], index: int) -> bool:
    if not 0 <= index < len(cell):
        return False
    text = cell[index][0]
    return bool(_SIGN.fullmatch(text)) or any(c.isdecimal() for c in text)


def _same_number(text: str, value: Decimal, locale: Locale) -> bool:
    bare = re.sub(r"[^\d., ]", "", text).strip(" .,")
    try:
        return parse_amount(bare, locale) == abs(value)
    except ParseError:
        return False


def _glued(cell: Sequence[tuple[str, Span]], value: Decimal, locale: Locale) -> bool:
    """The number is there, together with brackets, a sign or a currency symbol."""
    wanted = _digits(format(value, "f"))
    chunk: list[str] = []
    for text in [*(text for text, _ in cell), ""]:
        if _SIGN.fullmatch(text) or any(c.isdecimal() for c in text):
            chunk.append(text)
            continue
        if not all(_NUMBER.fullmatch(t) for t in chunk):
            joined = "".join(chunk)
            if _digits(joined) == wanted or _same_number(joined, value, locale):
                return True
        chunk = []
    return False


def find_amount(document: Document, value: Decimal, locale: Locale) -> tuple[list[Evidence], bool]:
    """Printed amounts equal to ``value``, and whether something may or may not be it."""
    key = (value, locale.decimal, locale.groups, locale.ambiguous_groups)
    if key not in document.searched:
        document.searched[key] = _search_amount(document, value, locale)
    return document.searched[key]  # type: ignore[no-any-return]


def _search_amount(
    document: Document, value: Decimal, locale: Locale
) -> tuple[list[Evidence], bool]:
    found: list[Evidence] = []
    doubtful = False
    wanted = _digits(format(value, "f"))
    for page in _each_page(document):
        for cell in _cells(page):
            if value == 0:
                doubtful |= any(text == "-" for text, _ in cell)
            doubtful |= bool(wanted) and _glued(cell, value, locale)
            for first, last in _number_runs(cell):
                parts = [text for text, _ in cell[first:last]]
                text = " ".join(parts).rstrip(".,")
                # "Row 3 500" may be the amount 500 after a row number.
                tails = set()
                if not parts[0].startswith("-"):
                    tails = {_digits("".join(parts[i:])) for i in range(1, len(parts))}
                doubtful |= bool(wanted) and wanted in tails
                signed = _clings(cell, first - 1) or _clings(cell, last)
                if _ENGLISH.fullmatch(text) and Decimal(text.replace(",", "")) == value:
                    doubtful = True
                try:
                    number = parse_amount(text, locale)
                except ParseError:
                    doubtful |= bool(wanted) and _digits(text) == wanted
                    continue
                if signed:
                    doubtful |= abs(number) == abs(value)
                elif number == value:
                    found.append(page.evidence([span for _, span in cell[first:last]]))
    return found, doubtful


def _date_spans(page: Page, locale: Locale) -> Iterator[tuple[int, int, date]]:
    """Dates read with certainty, each with its place in the page text."""
    scan = DATE_PATTERN if locale.day_first else ISO_PATTERN
    for pattern in (scan, *locale.date_patterns):
        for match in pattern.finditer(page.text):
            start, end = match.span()
            after = page.text[end : end + 5]
            # "131 grudnia", "20256", or "december 3 500" where 3 starts an amount.
            if (start and page.text[start - 1].isalnum()) or after[:1].isdigit():
                continue
            if match[0][-1].isdigit() and re.match(r" \d{3}(?!\d)", after):
                continue
            try:
                yield start, end, parse_date(match[0], locale)
            except ParseError:
                continue


def find_date(document: Document, value: date, locale: Locale) -> list[Evidence]:
    found: list[Evidence] = []
    for page in _each_page(document):
        spans = {(start, end) for start, end, day in _date_spans(page, locale) if day == value}
        found.extend(
            Evidence(page=page.number, text=page.text[start:end], start=start, end=end)
            for start, end in sorted(spans)
        )
    return found


# Ways of writing a date that no pack reads: slashes, dashes, short years, Roman months.
_OTHER_DATES = re.compile(
    r"\d{1,2}/\d{1,2}/\d{2,4}|\d{1,2}-\d{1,2}-\d{4}|\d{4}[./]\d{1,2}[./]\d{1,2}"
    r"|\d{1,2}\. ?\d{1,2}\. ?\d{2,4}|\d{1,2} [IVX]{1,4} \d{4}|\d{4}\. ?[IVX]{1,4}\."
    r"|[«\"„]\d{1,2}[»\"”] |\d{1,2}\.\s*$",
    re.M,
)


def _names_a_month(word: str, dotted: bool, locale: Locale) -> bool:
    low = word.casefold()
    return low in locale.months or (
        dotted and len(low) >= 3 and any(name.startswith(low) for name in locale.months)
    )


def has_unread_date(document: Document, locale: Locale) -> bool:
    """A month or a date is printed outside every date that could be read."""
    for page in _each_page(document):
        read = [(start, end) for start, end, _ in _date_spans(page, locale)]
        months = (
            m.span()
            for m in re.finditer(r"[^\W\d_]+", page.text)
            if _names_a_month(m[0], page.text[m.end() : m.end() + 1] == ".", locale)
        )
        others = (m.span() for m in _OTHER_DATES.finditer(page.text))
        for start, end in (*months, *others):
            if not any(start < right and left < end for left, right in read):
                return True
    return False


_PUNCTUATION = ".,:;()[]\"'„“”‚‘’«»"


def find_text(
    document: Document, value: str, fold: Callable[[str], str] = lambda s: s
) -> list[Evidence]:
    """Whole words whose folded form equals the folded value."""
    wanted = fold(normalize(value)).casefold().strip(_PUNCTUATION)
    found: list[Evidence] = []
    if not wanted:
        return found
    for page in _each_page(document):
        for cell in page.cells():
            words = [fold(normalize(s.text)).casefold() for s in cell]
            for first in range(len(cell)):
                joined = ""
                for last in range(first, len(cell)):
                    joined = f"{joined} {words[last]}".strip()
                    if joined.strip(_PUNCTUATION) == wanted:
                        found.append(page.evidence(cell[first : last + 1]))
                        break
                    if len(joined) > len(wanted) + 4:
                        break
    return found


def appears_in_running_text(document: Document, value: str) -> bool:
    """Present, but not as whole words of one cell: wrapped, or glued to something."""
    wanted = normalize(value).casefold()
    return any(wanted in normalize(p.text).casefold() for p in _each_page(document))


def find_identifier(document: Document, value: str) -> list[Evidence]:
    """Identifiers and IBANs, ignoring how they are spaced, boxed or labelled."""
    wanted = re.sub(r"[\s/-]", "", value).casefold()
    found: list[Evidence] = []
    if not wanted:
        return found
    for page in _each_page(document):
        lines: dict[int, list[Span]] = {}
        for cell in page.cells():
            for span in cell:
                lines.setdefault(page.text.count("\n", 0, span.start), []).append(span)
        for line in lines.values():
            for first in range(len(line)):
                joined = ""
                for last in range(first, len(line)):
                    part = normalize(line[last].text)
                    if last == first:
                        part = part.rpartition(":")[2]
                    joined += re.sub(r"[\s/-]", "", part).strip(_PUNCTUATION)
                    if joined.casefold() == wanted:
                        found.append(page.evidence(line[first : last + 1]))
                        break
                    if len(joined) >= len(wanted):
                        break
    return found
