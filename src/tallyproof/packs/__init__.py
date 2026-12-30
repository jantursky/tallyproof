"""Country packs and how they are found."""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from importlib.metadata import entry_points

from ..locales import Locale
from ..model import Relation, Status


@dataclass(frozen=True)
class Verdict:
    status: Status
    reason: str
    message: str


Validator = Callable[[str], Verdict]


@dataclass(frozen=True)
class Form:
    """Sums printed on an official statement form."""

    source: str
    """Official publication and its validity dates."""
    relations: tuple[Relation, ...]
    valid_from: str
    valid_to: str | None = None
    exclusive: tuple[tuple[str, str], ...] = ()
    """Row pairs, such as profit and loss, of which at most one holds an amount."""


@dataclass(frozen=True)
class Pack:
    code: str
    locale: Locale
    identifiers: Mapping[str, Validator] = field(default_factory=dict)
    """Field type to validator. A type without one is reported as unknown."""
    forms: Mapping[str, Form] = field(default_factory=dict)
    units: tuple[tuple[re.Pattern[str], int], ...] = ()
    """Phrases that state the unit of the amounts."""


def load_pack(code: str) -> Pack:
    """Find a pack registered in the ``tallyproof.packs`` entry point group."""
    found = entry_points(group="tallyproof.packs", name=code.lower())
    if not found:
        installed = sorted(e.name for e in entry_points(group="tallyproof.packs"))
        raise LookupError(f"no country pack {code!r}, installed: {', '.join(installed)}")
    pack = next(iter(found)).load()
    if not isinstance(pack, Pack):
        raise TypeError(f"entry point {code!r} is not a Pack")
    return pack
