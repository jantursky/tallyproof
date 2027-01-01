"""The checks. Each returns pass, fail or unknown and never guesses."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal, localcontext

from .document import Document
from .locales import ParseError, parse_amount, parse_canonical, parse_date, parse_iso
from .model import CheckResult, Evidence, ExtractedField, Period, Relation, Status
from .packs import Pack
from .source import (
    appears_in_running_text,
    find_amount,
    find_date,
    find_identifier,
    find_text,
    has_unread_date,
)
from .text import fold_lookalikes, mixed_script_words, normalize, strip_diacritics

IDENTIFIER_TYPES = ("company_id", "tax_id", "vat_id", "iban")
_MAX_EVIDENCE = 5


def _result(
    check: str,
    status: Status,
    reason: str,
    message: str,
    fields: Sequence[str] = (),
    evidence: Sequence[Evidence] = (),
) -> CheckResult:
    return CheckResult(
        check=check,
        status=status,
        reason=reason,
        message=message,
        fields=tuple(fields),
        evidence=tuple(evidence),
    )


def check_identifier(item: ExtractedField, pack: Pack) -> CheckResult:
    validator = pack.identifiers.get(item.type)
    if validator is None:
        return _result(
            "identifier",
            Status.UNKNOWN,
            "no_rule",
            f"the {pack.code} pack has no verified rule for {item.type}",
            [item.name],
        )
    verdict = validator(str(item.value))
    return _result("identifier", verdict.status, verdict.reason, verdict.message, [item.name])


def check_format(item: ExtractedField, pack: Pack) -> CheckResult:
    """The canonical value must be what the printed text says in this locale."""
    try:
        if item.type == "amount":
            value: object = parse_canonical(item.value)
        else:
            value = parse_iso(str(item.value))
    except ValueError:
        return _result(
            "format",
            Status.FAIL,
            "not_canonical",
            f"{item.value!r} is not a canonical {item.type}",
            [item.name],
        )
    if item.text is None:
        return _result(
            "format",
            Status.UNKNOWN,
            "no_printed_text",
            "the extractor did not report the printed text",
            [item.name],
        )
    try:
        parse = parse_amount if item.type == "amount" else parse_date
        printed: object = parse(item.text, pack.locale)
    except ParseError as error:
        return _result("format", Status.UNKNOWN, error.reason, str(error), [item.name])
    if printed == value:
        return _result(
            "format", Status.PASS, "text_matches", "value matches the printed text", [item.name]
        )
    return _result(
        "format",
        Status.FAIL,
        "text_differs",
        f"printed text {item.text!r} reads as {printed}, not {item.value}",
        [item.name],
    )


def check_source(item: ExtractedField, pack: Pack, document: Document | None) -> CheckResult:
    """The value must be printed in the document, on the stated page if given."""

    def result(
        status: Status, reason: str, message: str, evidence: Sequence[Evidence] = ()
    ) -> CheckResult:
        return _result("source", status, reason, message, [item.name], evidence)

    if document is None:
        return result(Status.UNKNOWN, "no_document", "no document was given")

    value = str(item.value)
    try:
        found, doubtful = _search(item, pack, document)
    except ParseError as error:
        return result(Status.UNKNOWN, error.reason, str(error))

    if found:
        if item.page is None:
            return result(
                Status.PASS, "found", "value is printed in the document", found[:_MAX_EVIDENCE]
            )
        on_page = [e for e in found if e.page == item.page]
        if on_page:
            return result(
                Status.PASS, "found", "value is printed on the page", on_page[:_MAX_EVIDENCE]
            )
        stated = Document([p for p in document.pages if p.number == item.page])
        if stated.pages and (_search(item, pack, stated)[1] or not _reliable(stated)):
            return result(
                Status.UNKNOWN,
                "page_unclear",
                f"page {item.page} cannot be read with certainty",
                found[:_MAX_EVIDENCE],
            )
        return result(
            Status.FAIL,
            "wrong_page",
            f"value is not on page {item.page}, only elsewhere",
            found[:_MAX_EVIDENCE],
        )

    if item.type == "text":
        for reason, message, fold in (
            ("diacritics_differ", "source differs in diacritics", strip_diacritics),
            ("script_differs", "source differs in Latin and Cyrillic letters", fold_lookalikes),
        ):
            close = find_text(document, value, fold)
            if close:
                status = Status.FAIL if _reliable(document) else Status.UNKNOWN
                return result(status, reason, message, close[:_MAX_EVIDENCE])

    if doubtful:
        unclear = {
            "amount": "number_ambiguous",
            "date": "date_format",
            "text": "partial_match",
        }[item.type]
        return result(Status.UNKNOWN, unclear, "something printed may or may not be this value")
    if not _reliable(document):
        return result(
            Status.UNKNOWN,
            "unreadable_pages",
            "not found, but some pages cannot be read with certainty",
        )
    return result(Status.FAIL, "not_found", "value is not printed in the document")


def _search(item: ExtractedField, pack: Pack, document: Document) -> tuple[list[Evidence], bool]:
    """Matches, and whether something printed may or may not be the value."""
    value = str(item.value)
    if item.type == "amount":
        return find_amount(document, parse_canonical(item.value), pack.locale)
    if item.type == "date":
        found = find_date(document, parse_iso(value), pack.locale)
        return found, not found and has_unread_date(document, pack.locale)
    if item.type in IDENTIFIER_TYPES:
        return find_identifier(document, value), False
    found = find_text(document, value)
    return found, not found and appears_in_running_text(document, value)


def _reliable(document: Document) -> bool:
    return bool(document.pages) and all(p.readable and p.reliable for p in document.pages)


def check_script(item: ExtractedField) -> CheckResult | None:
    mixed = mixed_script_words(normalize(str(item.value)))
    if not mixed:
        return None
    return _result(
        "script",
        Status.FAIL,
        "mixed_script",
        f"Latin and Cyrillic letters in one word: {', '.join(mixed)}",
        [item.name],
    )


def check_relations(
    relations: Sequence[Relation],
    amounts: Mapping[str, ExtractedField],
    tolerance: Decimal,
    exclusive: Sequence[tuple[str, str]] = (),
    blank: Mapping[str, Evidence] | None = None,
    of_form: Sequence[Relation] = (),
) -> list[CheckResult]:
    """Check every relation once per column that has any of its rows.

    The empty row of an exclusive pair counts as zero when the other one is there.
    In a sum of a known form, a cell printed blank counts as zero too.
    """
    results = []
    columns = sorted({name.rpartition(".")[2] for name in amounts if "." in name})
    partner = {a: b for pair in exclusive for a, b in (pair, pair[::-1])}
    for relation in relations:
        rows = (relation.total, *relation.plus, *relation.minus)
        title = relation.label or f"row {relation.total}"
        checked = False
        applicable = [c for c in columns if relation.columns is None or c in relation.columns]
        for column in applicable:
            names = [f"{row}.{column}" for row in rows]
            present = [n for n in names if n in amounts]
            if not present:
                if not (blank and relation in of_form and all(n in blank for n in names)):
                    continue
                checked = True
                results.append(
                    _result(
                        "sum",
                        Status.PASS,
                        "sum_ok",
                        f"{title} ({column}): every cell is printed blank",
                        evidence=[blank[n] for n in names],
                    )
                )
                continue
            checked = True
            empty = {n: blank[n] for n in names if n in blank} if blank else {}
            if relation not in of_form:
                empty = {}
            results.append(
                _check_sum(relation, column, title, amounts, tolerance, present, partner, empty)
            )
        if not checked:
            results.append(
                _result(
                    "sum", Status.UNKNOWN, "rows_missing", f"{title}: none of its rows extracted"
                )
            )
    return results


def _holds_amount(item: ExtractedField | None) -> bool:
    try:
        return item is not None and parse_canonical(item.value) != 0
    except ParseError:
        return False


def _check_sum(
    relation: Relation,
    column: str,
    title: str,
    amounts: Mapping[str, ExtractedField],
    tolerance: Decimal,
    present: Sequence[str],
    partner: Mapping[str, str],
    blank: Mapping[str, Evidence],
) -> CheckResult:
    title = f"{title} ({column})"
    values: dict[str, Decimal] = {}
    missing = []
    for row in (relation.total, *relation.plus, *relation.minus):
        item = amounts.get(f"{row}.{column}")
        try:
            values[row] = parse_canonical(item.value) if item else Decimal(0)
        except ParseError as error:
            return _result("sum", Status.UNKNOWN, error.reason, f"{title}: {error}", present)
        if (
            item is None
            and f"{row}.{column}" not in blank
            and not _holds_amount(amounts.get(f"{partner.get(row)}.{column}"))
        ):
            missing.append(row)
    if missing:
        return _result(
            "sum",
            Status.UNKNOWN,
            "rows_missing",
            f"{title}: rows not extracted: {', '.join(missing)}",
            present,
        )
    with localcontext(prec=60):
        expected = sum((values[r] for r in relation.plus), Decimal(0)) - sum(
            (values[r] for r in relation.minus), Decimal(0)
        )
        difference = values[relation.total] - expected
    if abs(difference) <= tolerance:
        note = f", {len(blank)} blank cells counted as zero" if blank else ""
        return _result(
            "sum", Status.PASS, "sum_ok", f"{title}: adds up{note}", present, list(blank.values())
        )
    return _result(
        "sum",
        Status.FAIL,
        "sum_differs",
        f"{title}: {values[relation.total]} stated, {expected} computed, "
        f"difference {difference}, tolerance {tolerance}",
        present,
        list(blank.values()),
    )


def check_exclusive(
    pairs: Sequence[tuple[str, str]], amounts: Mapping[str, ExtractedField]
) -> list[CheckResult]:
    """At most one row of a pair holds an amount, and it is not negative."""
    results = []
    columns = sorted({name.rpartition(".")[2] for name in amounts})
    for pair in pairs:
        for column in columns:
            names = [n for row in pair if (n := f"{row}.{column}") in amounts]
            if not names:
                continue
            title = f"rows {pair[0]} and {pair[1]} ({column})"
            try:
                values = [parse_canonical(amounts[n].value) for n in names]
            except ParseError as error:
                status, reason, message = Status.UNKNOWN, error.reason, str(error)
            else:
                if any(v < 0 for v in values):
                    status, reason = Status.FAIL, "negative_row"
                    message = f"{title}: the amount is written without a minus sign"
                elif sum(v != 0 for v in values) > 1:
                    status, reason = Status.FAIL, "exclusive_rows"
                    message = f"{title}: both hold an amount"
                elif len(names) < 2:
                    continue  # nothing can be said about a row that was not extracted
                else:
                    status, reason, message = Status.PASS, "exclusive_ok", f"{title}: one amount"
            results.append(_result("exclusive", status, reason, message, names))
    return results


@dataclass(frozen=True)
class Unit:
    multiplier: int | None
    result: CheckResult


def check_unit(declared: int | None, pack: Pack, document: Document | None) -> Unit:
    """Compare the declared unit with what the document states."""
    stated: dict[int, Evidence] = {}
    for page in document.pages if document else []:
        for pattern, multiplier in pack.units:
            match = pattern.search(page.text)
            if match:
                stated.setdefault(
                    multiplier,
                    Evidence(page=page.number, text=match[0], start=match.start(), end=match.end()),
                )

    def unit(multiplier: int | None, status: Status, reason: str, message: str) -> Unit:
        return Unit(
            multiplier,
            _result("unit", status, reason, message, evidence=list(stated.values())),
        )

    if len(stated) > 1:
        return unit(None, Status.UNKNOWN, "unit_conflict", "the document states several units")
    found = next(iter(stated), None)
    if found is None:
        return unit(declared, Status.UNKNOWN, "unit_not_stated", "no unit found in the document")
    if declared is not None and declared != found:
        return unit(
            None, Status.FAIL, "unit_differs", f"document states {found}, extraction {declared}"
        )
    return unit(found, Status.PASS, "unit_ok", f"amounts are in multiples of {found}")


def check_period(period: Period, pack: Pack, document: Document | None) -> list[CheckResult]:
    """Dates of the two columns are ordered and printed in the document."""
    problems = []
    if period.start and period.start > period.end:
        problems.append("the period starts after it ends")
    if period.previous_end and period.previous_end >= (period.start or period.end):
        problems.append("the previous period does not end before the current one")
    if (
        period.previous_start
        and period.previous_end
        and period.previous_start > period.previous_end
    ):
        problems.append("the previous period starts after it ends")
    if problems:
        return [_result("period", Status.FAIL, "period_order", "; ".join(problems))]
    if period.previous_end is None:
        results = [
            _result("period", Status.UNKNOWN, "no_previous_period", "no previous period to compare")
        ]
    elif period.start and period.start - period.previous_end != timedelta(days=1):
        results = [
            _result(
                "period",
                Status.UNKNOWN,
                "period_gap",
                "the previous period does not end the day before the current one starts",
            )
        ]
    else:
        results = [_result("period", Status.PASS, "period_order_ok", "periods are ordered")]
    for name, value in (
        ("start", period.start),
        ("end", period.end),
        ("previous_start", period.previous_start),
        ("previous_end", period.previous_end),
    ):
        if value is None:
            continue
        item = ExtractedField(name=f"period.{name}", type="date", value=value.isoformat())
        results.append(check_source(item, pack, document))
    return results
