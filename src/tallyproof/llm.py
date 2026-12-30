"""Provider neutral interface to an extractor. The checks never call it."""

from __future__ import annotations

from typing import Protocol

from .document import Document
from .model import Extraction


class Extractor(Protocol):
    def extract(self, document: Document, country: str) -> Extraction: ...
