"""Run the checks over the synthetic cases and count what they catch."""

from __future__ import annotations

import json
from collections.abc import Iterable, Sequence
from dataclasses import asdict, dataclass

from pydantic import ValidationError

from ..engine import verify
from ..llm import Complete
from ..model import ExtractedField, Extraction, Status
from .synthetic import COUNTRIES, KINDS, Case, make_case

SIMULATED = "simulated errors"


@dataclass
class Tally:
    documents: int = 0
    unanswered: int = 0
    """Documents for which the model gave no usable answer. Nothing else counts them."""
    errors: int = 0
    failed: int = 0
    """Errors reported as ``fail``."""
    unknown: int = 0
    """Errors sent to review as ``unknown``."""
    missed: int = 0
    """Errors reported as ``pass``."""
    correct: int = 0
    false_alarms: int = 0
    """Correct fields reported as ``fail`` for no planted or made error."""
    also_flagged: int = 0
    """Correct fields that fail together with a wrong one, such as the rest of a sum."""
    unsure: int = 0
    """Correct fields reported as ``unknown``."""

    def add(self, other: Tally) -> None:
        for name, value in asdict(other).items():
            setattr(self, name, getattr(self, name) + value)


def _same(field: ExtractedField, truth: ExtractedField) -> bool:
    a, b = str(field.value), str(truth.value)
    if truth.type in ("company_id", "tax_id", "vat_id", "iban"):
        return a.replace(" ", "") == b.replace(" ", "")
    return a == b


def score(case: Case, proposed: Extraction) -> Tally:
    report = verify(proposed, case.document)
    truth = {f.name: f for f in case.truth.fields}
    given = {f.name: f for f in proposed.fields}
    statuses = {f.name: f.status for f in report.fields}
    wrong = {n for n, f in truth.items() if n not in given or not _same(given[n], f)}

    # A value that was left out has no result of its own. It is noticed when a sum
    # that needs it can no longer be confirmed.
    errors = [
        (name,) if name in given else (name, *_sum_partners(case, name)) for name in sorted(wrong)
    ] + list(case.defects)
    tally = Tally(documents=1, errors=len(errors))
    for names in errors:
        found = [statuses[n] for n in names if n in statuses]
        # A missing field is noticed only when a check names it.
        found += [r.status for r in report.results if set(names) & set(r.fields)]
        _count(tally, found)
    # A unit left out is no error when the document itself states it.
    if (proposed.unit or report.unit) != case.truth.unit:
        tally.errors += 1
        _count(tally, [r.status for r in report.results if r.check == "unit"])

    involved = wrong | {name for names in case.defects for name in names}
    for name, status in statuses.items():
        if name in involved:
            continue
        tally.correct += 1
        if status is Status.UNKNOWN:
            tally.unsure += 1
        elif status is Status.FAIL:
            failures = (r for r in report.results if r.status is Status.FAIL and name in r.fields)
            if all(involved & set(r.fields) for r in failures):
                tally.also_flagged += 1
            else:
                tally.false_alarms += 1
    return tally


def _sum_partners(case: Case, name: str) -> list[str]:
    row, _, column = name.rpartition(".")
    return [
        f"{other}.{column}"
        for relation in case.truth.relations
        if row in (rows := (relation.total, *relation.plus, *relation.minus))
        for other in rows
        if other != row
    ]


def _count(tally: Tally, statuses: Sequence[Status]) -> None:
    if Status.FAIL in statuses:
        tally.failed += 1
    elif Status.UNKNOWN in statuses:
        tally.unknown += 1
    else:
        tally.missed += 1


def prompt(case: Case) -> str:
    wanted = "\n".join(f"- {f.name} ({f.type})" for f in case.truth.fields)
    pages = "\n\n".join(f"--- page {n} ---\n{t}" for n, t in enumerate(case.pages, start=1))
    return f"""Extract data from this financial statement, country {case.country}.
Answer with JSON only, in this shape:
{{"unit": 1, "fields": [{{"name": "...", "value": "...", "text": "...", "page": 1}}]}}
unit is the multiplier of the amounts: 1, 1000 or 1000000.
value: amounts as -1234.56 without separators, dates as 2025-12-31, everything else
as printed. text is the value exactly as printed. Amount names are row.column: the
first number on a row is "current", the second "previous".
Copy what is printed, even if it looks wrong. Fields:
{wanted}

{pages}
"""


def parse_answer(case: Case, answer: str) -> Extraction:
    """Read a model answer. A field that cannot be used counts as not extracted."""
    start, end = answer.find("{"), answer.rfind("}")
    data = json.loads(answer[start : end + 1])
    types = {f.name: f.type for f in case.truth.fields}
    fields: dict[str, ExtractedField] = {}
    for item in data["fields"]:
        try:
            name = item["name"]
            fields[name] = ExtractedField(
                name=name,
                type=types[name],
                value=item["value"],
                text=item.get("text"),
                page=item.get("page"),
            )
        except (KeyError, TypeError, ValidationError):
            continue
    unit = data.get("unit")
    update = {
        "fields": tuple(fields.values()),
        "unit": unit if unit in (1, 1000, 1000000) else None,
    }
    return case.truth.model_copy(update=update)


def cases(countries: Iterable[str], documents: int, seed: int) -> list[Case]:
    """For each country and number: one clean document and one per planted error."""
    return [
        make_case(country, kind, seed + number)
        for country in countries
        for number in range(documents)
        for kind in (None, *KINDS)
    ]


Results = dict[str, dict[str, Tally]]
"""Tallies by country, and by planted error."""


def run(todo: Sequence[Case], model: Complete | None = None) -> Results:
    """Without a model the planted errors stand in for the mistakes of one."""
    results: Results = {"country": {}, "kind": {}}
    for case in todo:
        if model is None:
            tally = score(case, case.proposed)
        else:
            # A model reads the printed document itself; only document defects are planted.
            if case.kind is not None and not case.defects:
                continue
            try:
                proposed = parse_answer(case, model(prompt(case)))
            except Exception:
                # Network, process and format problems differ by provider.
                tally = Tally(unanswered=1)
            else:
                tally = score(case, proposed)
        for group, key in (("country", case.country), ("kind", case.kind or "clean")):
            results[group].setdefault(key, Tally()).add(tally)
    return results


_COLUMNS = (
    ("documents", "documents"),
    ("errors", "errors"),
    ("failed", "caught: fail"),
    ("unknown", "caught: unknown"),
    ("missed", "missed"),
    ("false_alarms", "false alarms"),
    ("also_flagged", "also flagged"),
    ("unsure", "unsure"),
    ("correct", "correct fields"),
    ("unanswered", "unanswered"),
)


def _table(title: str, rows: dict[str, Tally]) -> list[str]:
    total = Tally()
    for tally in rows.values():
        total.add(tally)
    lines = [
        "| " + " | ".join((title, *(label for _, label in _COLUMNS))) + " |",
        "|---" * (len(_COLUMNS) + 1) + "|",
    ]
    for key, tally in (*rows.items(), ("total", total)):
        cells = (str(getattr(tally, name)) for name, _ in _COLUMNS)
        lines.append("| " + " | ".join((key, *cells)) + " |")
    return lines


def markdown(by_model: dict[str, Results]) -> str:
    lines = []
    for model, results in by_model.items():
        lines += [f"## {model}", ""]
        lines += [*_table("country", results["country"]), ""]
        lines += [*_table("planted error", results["kind"]), ""]
    return "\n".join(lines)


def to_json(by_model: dict[str, Results]) -> str:
    plain = {
        model: {g: {k: asdict(t) for k, t in rows.items()} for g, rows in results.items()}
        for model, results in by_model.items()
    }
    return json.dumps(plain, indent=2) + "\n"


__all__ = ["COUNTRIES", "SIMULATED", "Results", "Tally", "cases", "markdown", "run", "to_json"]
