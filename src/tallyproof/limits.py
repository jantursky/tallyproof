"""How much one request to a service may cost to check."""

from __future__ import annotations

from .model import Extraction

MAX_PDF_BYTES = 20 * 1024 * 1024
MAX_JSON_BYTES = 2 * 1024 * 1024
MAX_FIELDS = 2000
MAX_RELATIONS = 300
MAX_TERMS = 5000
MAX_COLUMNS = 12


def check_limits(extraction: Extraction) -> None:
    """Refuse an extraction that names its fields badly or is too large to check."""
    names = [f.name for f in extraction.fields]
    if len(names) != len(set(names)):
        raise ValueError("field names must be unique")
    if any(not n.isprintable() or n in (".", "..") for n in names):
        raise ValueError("a field name must be printable and not '.' or '..'")
    relations = extraction.relations
    columns = {n.rpartition(".")[2] for n in names if "." in n}
    terms = sum(len(r.plus) + len(r.minus) for r in relations)
    if (
        len(names) > MAX_FIELDS
        or len(relations) > MAX_RELATIONS
        or terms > MAX_TERMS
        or len(columns) > MAX_COLUMNS
        or len(extraction.rows) > MAX_FIELDS
        or len(extraction.columns) > MAX_COLUMNS
    ):
        raise ValueError(
            f"at most {MAX_FIELDS} fields, {MAX_RELATIONS} relations, "
            f"{MAX_TERMS} terms and {MAX_COLUMNS} columns"
        )
