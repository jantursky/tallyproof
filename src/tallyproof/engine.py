"""Run every applicable check over an extraction."""

from __future__ import annotations

from collections import Counter

from .checks import (
    IDENTIFIER_TYPES,
    check_exclusive,
    check_format,
    check_identifier,
    check_period,
    check_relations,
    check_script,
    check_source,
    check_unit,
)
from .document import Document
from .model import (
    CheckResult,
    Evidence,
    ExtractedField,
    Extraction,
    FieldReport,
    Relation,
    Report,
    Status,
    combine,
)
from .packs import Pack, load_pack
from .position import blank_cells, check_positions


def verify(
    extraction: Extraction,
    document: Document | None = None,
    *,
    pack: Pack | None = None,
    position: bool = True,
) -> Report:
    """Check an extraction. Without a document, nothing about the source can pass.

    ``position`` ties amounts to their row and column. It runs on documents read
    from a PDF; plain text has no real places on a page.
    """
    pack = pack or load_pack(extraction.country)
    repeated = [n for n, count in Counter(f.name for f in extraction.fields).items() if count > 1]
    if repeated:
        raise ValueError(f"field names must be unique, repeated: {', '.join(sorted(repeated))}")

    own = pack.documents.get(extraction.form or "")
    results: list[CheckResult] = []
    for item in extraction.fields:
        if item.type in IDENTIFIER_TYPES:
            results.append(check_identifier(item, pack))
        if item.type in ("amount", "date") and (item.text is not None or item.type == "date"):
            # A rate is an amount printed with its percent sign.
            if own and item.text is not None:
                item = item.model_copy(update={"text": item.text.removesuffix("%").strip()})
            results.append(check_format(item, pack))
        if item.type == "text" and (mixed := check_script(item)):
            results.append(mixed)
        found = own.find(item, document) if own else None
        results.append(found or check_source(item, pack, document))

    if position and document is not None and document.positioned:
        results.extend(check_positions(extraction, pack, document))

    amounts: dict[str, ExtractedField] = {
        f.name: f for f in extraction.fields if f.type == "amount"
    }
    unit = check_unit(extraction.unit, pack, document)
    if amounts and not own:
        results.append(unit.result)
    if own:
        results.extend(own.check(extraction))

    # A document with rules of its own has no form sums; declared relations still run.
    relations, exclusive, form_problem = (
        (list(extraction.relations), (), None) if own else _relations(extraction, pack)
    )
    if form_problem:
        results.append(form_problem)
    of_form: tuple[Relation, ...] = ()
    blank: dict[str, Evidence] = {}
    form = pack.forms.get(extraction.form or "")
    if position and document is not None and document.positioned and form and not form_problem:
        of_form = form.relations
        blank = blank_cells(extraction, pack, document, _absent(of_form, amounts))
    results.extend(
        check_relations(relations, amounts, extraction.tolerance, exclusive, blank, of_form)
    )
    results.extend(check_exclusive(exclusive, amounts))
    columns = {name.rpartition(".")[2] for name in amounts if "." in name}
    previous = extraction.period.previous_end if extraction.period else None
    if relations and previous and "current" in columns and "previous" not in columns:
        results.append(
            CheckResult(
                check="sum",
                status=Status.UNKNOWN,
                reason="column_missing",
                message="there is a previous period, but none of its amounts were extracted",
            )
        )

    if extraction.period:
        results.extend(check_period(extraction.period, pack, document))

    fields = tuple(
        FieldReport(
            name=f.name,
            value=str(f.value),
            status=combine(r.status for r in results if f.name in r.fields),
        )
        for f in extraction.fields
    )
    return Report(
        status=combine([*(r.status for r in results), *(f.status for f in fields)]),
        unit=extraction.unit if own else unit.multiplier,
        fields=fields,
        results=tuple(results),
    )


def _absent(relations: tuple[Relation, ...], amounts: dict[str, ExtractedField]) -> list[str]:
    """Amounts a sum needs, in a column that was extracted, that are not there."""
    columns = {name.rpartition(".")[2] for name in amounts if "." in name}
    return sorted(
        {
            name
            for relation in relations
            for column in columns
            if relation.columns is None or column in relation.columns
            for row in (relation.total, *relation.plus, *relation.minus)
            if (name := f"{row}.{column}") not in amounts
        }
    )


def _relations(
    extraction: Extraction, pack: Pack
) -> tuple[list[Relation], tuple[tuple[str, str], ...], CheckResult | None]:
    relations = list(extraction.relations)
    if extraction.form is None:
        if relations:
            return relations, (), None
        reason, message = "no_relations", "no form or relations given, sums were not checked"
    else:
        form = pack.forms.get(extraction.form)
        if form is None:
            reason = "form_not_verified"
            message = f"the {pack.code} pack has no verified form {extraction.form!r}"
        else:
            period_end = extraction.period.end.isoformat() if extraction.period else None
            if period_end is None:
                reason, message = "form_validity", "no period, form validity cannot be checked"
            elif period_end < form.valid_from or (form.valid_to and period_end > form.valid_to):
                reason = "form_validity"
                message = f"form {extraction.form!r} is not valid for {period_end}"
            else:
                return [*form.relations, *relations], form.exclusive, None
    if extraction.form is None and not any(f.type == "amount" for f in extraction.fields):
        return relations, (), None
    problem = CheckResult(check="form", status=Status.UNKNOWN, reason=reason, message=message)
    return relations, (), problem
