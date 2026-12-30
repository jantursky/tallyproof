"""Deterministic checks for data extracted from financial statements."""

from .document import Document
from .engine import verify
from .model import (
    Box,
    CheckResult,
    Evidence,
    ExtractedField,
    Extraction,
    FieldReport,
    Period,
    Relation,
    Report,
    Status,
)
from .packs import Form, Pack, Verdict, load_pack

__all__ = [
    "Box",
    "CheckResult",
    "Document",
    "Evidence",
    "ExtractedField",
    "Extraction",
    "FieldReport",
    "Form",
    "Pack",
    "Period",
    "Relation",
    "Report",
    "Status",
    "Verdict",
    "load_pack",
    "verify",
]
