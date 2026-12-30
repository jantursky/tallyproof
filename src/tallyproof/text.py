"""Text folding used to compare extracted strings with the source."""

from __future__ import annotations

import re
import unicodedata

_DASHES = str.maketrans({c: "-" for c in "‐‑‒–—−"} | {c: "'" for c in "’ʼ‘′"})

# Cyrillic letters that look like Latin ones, mapped to the Latin letter.
_LOOKALIKES = str.maketrans("аеіорсухАВЕІКМНОРСТХ", "aeiopcyxABEIKMHOPCTX")


def normalize(value: str) -> str:
    """Compatibility forms, dashes, apostrophes and whitespace unified. Letters are kept."""
    return " ".join(unicodedata.normalize("NFKC", value).translate(_DASHES).split())


# Letters that carry a mark Unicode does not decompose.
_STROKED = str.maketrans("łŁđĐøØ", "lLdDoO")


def strip_diacritics(value: str) -> str:
    decomposed = unicodedata.normalize("NFD", value.translate(_STROKED))
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def fold_lookalikes(value: str) -> str:
    return value.translate(_LOOKALIKES)


def mixed_script_words(value: str) -> list[str]:
    """Words that contain both Latin and Cyrillic letters."""
    mixed = []
    for word in re.split(r"[\s\-/]+", value):
        scripts = {unicodedata.name(c, "").split(" ", 1)[0] for c in word if c.isalpha()}
        if {"LATIN", "CYRILLIC"} <= scripts:
            mixed.append(word)
    return mixed
