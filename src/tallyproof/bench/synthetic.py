"""Small invented statements for each country, and errors planted in them.

Every name, number and identifier is made up. Identifiers are built from nines,
so that they are recognisably fake while their check digits can still be right.
The sums are declared in the extraction; the official form formulas of the packs
are not exercised here.
"""

from __future__ import annotations

import random
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import date

from stdnum.iso7064 import mod_97_10

from ..document import Document
from ..model import ExtractedField, Extraction, FieldType, Period, Relation

COUNTRIES = ("SK", "CZ", "PL", "DE", "HU", "UA")
COLUMNS = ("current", "previous")
END, PREVIOUS_END = date(2025, 12, 31), date(2024, 12, 31)
ROWS = (
    "bs.001", "bs.002", "bs.003", "bs.004", "bs.005", "bs.006", "bs.007",
    "is.001", "is.002", "is.003",
)  # fmt: skip
RELATIONS = (
    Relation(total="bs.004", plus=("bs.001", "bs.002", "bs.003"), label="total assets"),
    Relation(total="bs.007", plus=("bs.005", "bs.006"), label="total equity and liabilities"),
    Relation(total="bs.004", plus=("bs.007",), label="assets = equity + liabilities"),
    Relation(total="is.003", plus=("is.001",), minus=("is.002",), label="profit"),
)


@dataclass(frozen=True)
class _Country:
    group: str
    unit_line: str
    date_long: str
    date_short: str
    company: str
    balance: str
    income: str
    labels: tuple[str, ...]
    identifier: FieldType
    iban_digits: int


_COUNTRIES = {
    "SK": _Country(
        " ", "Údaje v tisícoch eur", "31. decembra 2025", "31. 12. 2024",
        "Vzorová Účtovňa {}, s. r. o.", "Súvaha", "Výkaz ziskov a strát",
        ("Neobežný majetok", "Zásoby", "Peniaze", "Majetok spolu", "Vlastné imanie",
         "Záväzky", "Vlastné imanie a záväzky", "Výnosy", "Náklady", "Zisk"),
        "company_id", 20,
    ),
    "CZ": _Country(
        " ", "Údaje v tisících Kč", "31. prosince 2025", "31. 12. 2024",
        "Vzorová Účetní {}, s. r. o.", "Rozvaha", "Výkaz zisku a ztráty",
        ("Stálá aktiva", "Zásoby", "Peníze", "Aktiva celkem", "Vlastní kapitál",
         "Cizí zdroje", "Pasiva celkem", "Výnosy", "Náklady", "Zisk"),
        "company_id", 20,
    ),
    "PL": _Country(
        " ", "Dane w tys. zł", "31 grudnia 2025 r.", "31.12.2024",
        "Przykładowa Spółka Żółw {}", "Bilans", "Rachunek zysków i strat",
        ("Aktywa trwałe", "Zapasy", "Środki pieniężne", "Aktywa razem", "Kapitał własny",
         "Zobowiązania", "Pasywa razem", "Przychody", "Koszty", "Zysk"),
        "tax_id", 24,
    ),
    "DE": _Country(
        ".", "Angaben in TEUR", "31. Dezember 2025", "31.12.2024",
        "Müster Prüfgesellschaft {} GmbH", "Bilanz", "Gewinn- und Verlustrechnung",
        ("Anlagevermögen", "Vorräte", "Guthaben", "Summe Aktiva", "Eigenkapital",
         "Verbindlichkeiten", "Summe Passiva", "Erträge", "Aufwendungen", "Jahresüberschuss"),
        "vat_id", 18,
    ),
    "HU": _Country(
        " ", "adatok ezer forintban", "2025. december 31.", "2024.12.31.",
        "Minta Könyvelő {} Kft.", "Mérleg", "Eredménykimutatás",
        ("Befektetett eszközök", "Készletek", "Pénzeszközök", "Eszközök összesen", "Saját tőke",
         "Kötelezettségek", "Források összesen", "Bevételek", "Ráfordítások", "Eredmény"),
        "tax_id", 24,
    ),
    "UA": _Country(
        " ", "Одиниця виміру: тис. грн", "31 грудня 2025 р.", "31.12.2024",
        "ТОВ Зразкова Їжачок {}", "Баланс", "Звіт про фінансові результати",
        ("Необоротні активи", "Запаси", "Гроші", "Баланс активу", "Власний капітал",
         "Зобовʼязання", "Баланс пасиву", "Доходи", "Витрати", "Прибуток"),
        "company_id", 25,
    ),
}  # fmt: skip


@dataclass(frozen=True)
class Case:
    """One document, what it really says and what an extractor claims."""

    country: str
    kind: str | None
    """Planted error, ``None`` for a clean document."""
    pages: tuple[str, ...]
    truth: Extraction
    """What is printed. A document defect is printed, so it is part of the truth."""
    defects: tuple[tuple[str, ...], ...] = ()
    """Errors in the document itself, each as the fields a reviewer should be sent to."""
    proposed: Extraction = field(default=None)  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.proposed is None:
            object.__setattr__(self, "proposed", self.truth)

    @property
    def document(self) -> Document:
        return Document.from_text(*self.pages)


def _identifier(country: str, rng: random.Random) -> str:
    serial = f"{rng.randrange(100):02d}"
    if country == "CZ":
        stem = f"99999{serial}"
        total = sum(int(d) * w for w, d in enumerate(reversed(stem), start=2))
        return stem + str({0: 1, 1: 0, 10: 1}.get(total % 11, 11 - total % 11))
    if country == "HU":
        # The pack cannot judge a stem whose weighted sum ends in zero.
        while True:
            stem = f"99999{rng.randrange(100):02d}"
            total = sum(int(d) * w for d, w in zip(stem, (9, 7, 3, 1, 9, 7, 3), strict=True))
            if total % 10:
                return f"{stem}{10 - total % 10}201"
    if country == "PL":
        return f"99999999{serial}"
    if country == "DE":
        return f"DE9999999{serial}"
    return f"999999{serial}"


def _iban(country: str, digits: int, rng: random.Random) -> str:
    account = "9999" + "".join(str(rng.randrange(10)) for _ in range(digits - 4))
    check = mod_97_10.calc_check_digits("".join(str(int(c, 36)) for c in account + country))
    return f"{country}{check}{account}"


def _amounts(rng: random.Random) -> dict[str, int]:
    values: dict[str, int] = {}
    for column in COLUMNS:
        assets = [rng.randrange(1000, 900000) for _ in range(3)]
        equity = rng.randrange(500, sum(assets) - 500)
        revenue = rng.randrange(500000, 3000000)
        costs = rng.randrange(1000, revenue - 1000)
        numbers = (*assets, sum(assets), equity, sum(assets) - equity, sum(assets),
                   revenue, costs, revenue - costs)  # fmt: skip
        values |= {f"{row}.{column}": n for row, n in zip(ROWS, numbers, strict=True)}
    return values


def _printed(number: int, group: str) -> str:
    return f"{number:,}".replace(",", group)


def _render(country: str, values: dict[str, str]) -> tuple[str, ...]:
    """The two pages of a statement, printing exactly ``values``."""
    c = _COUNTRIES[country]
    head = [
        values["company_name"],
        f"ID    {values['identifier']}",
        f"IBAN    {values['iban']}",
        f"{c.date_long}    {c.date_short}",
        c.unit_line,
    ]
    pages = []
    for title, part in ((c.balance, "bs"), (c.income, "is")):
        lines = [title, *head]
        for row, label in zip(ROWS, c.labels, strict=True):
            if row.startswith(part):
                numbers = (_printed(int(values[f"{row}.{column}"]), c.group) for column in COLUMNS)
                lines.append("    ".join((row, label, *numbers)))
        pages.append("\n".join(lines))
    return tuple(pages)


def clean_case(country: str, rng: random.Random) -> Case:
    c = _COUNTRIES[country]
    amounts = _amounts(rng)
    name = c.company.format(rng.randrange(10, 99))
    identifier = _identifier(country, rng)
    iban = _iban(country, c.iban_digits, rng)
    fields = [
        ExtractedField(name="company_name", type="text", value=name, page=1),
        ExtractedField(name="identifier", type=c.identifier, value=identifier, page=1),
        ExtractedField(name="iban", type="iban", value=iban, page=1),
        ExtractedField(
            name="statement_date",
            type="date",
            value=END.isoformat(),
            text=c.date_long,
            page=1,
        ),
    ]
    for key, number in amounts.items():
        fields.append(
            ExtractedField(
                name=key,
                type="amount",
                value=str(number),
                text=_printed(number, c.group),
                page=1 if key.startswith("bs") else 2,
            )
        )
    truth = Extraction(
        country=country,
        fields=tuple(fields),
        relations=RELATIONS,
        unit=1000,
        period=Period(end=END, previous_end=PREVIOUS_END),
    )
    values = {f.name: str(f.value) for f in truth.fields}
    return Case(country, None, _render(country, values), truth)


def _values(extraction: Extraction) -> dict[str, str]:
    return {f.name: str(f.value) for f in extraction.fields}


def _with(case: Case, changes: dict[str, str]) -> Extraction:
    """The extraction with other values. The printed text an extractor reports follows."""
    group = _COUNTRIES[case.country].group
    fields = []
    for f in case.truth.fields:
        if f.name in changes:
            value = changes[f.name]
            text = _printed(int(value), group) if f.type == "amount" else None
            f = ExtractedField(name=f.name, type=f.type, value=value, text=text, page=f.page)
        fields.append(f)
    return case.truth.model_copy(update={"fields": tuple(fields)})


def _other_digit(text: str, rng: random.Random) -> str:
    places = [i for i, c in enumerate(text) if c.isdecimal()]
    i = rng.choice(places[1:])
    return text[:i] + str((int(text[i]) + rng.randrange(1, 10)) % 10) + text[i + 1 :]


def _amount_name(rng: random.Random) -> str:
    return f"{rng.choice(ROWS)}.{rng.choice(COLUMNS)}"


def _misread(change: Callable[[int, random.Random], int]) -> Callable[..., Case]:
    def plant(case: Case, rng: random.Random) -> Case:
        name = _amount_name(rng)
        value = change(int(_values(case.truth)[name]), rng)
        return replace(case, proposed=_with(case, {name: str(value)}))

    return plant


def _swapped_digits(number: int, rng: random.Random) -> int:
    digits = str(number)
    places = [i for i in range(len(digits) - 1) if digits[i] != digits[i + 1]]
    if not places:
        return number + 9
    i = rng.choice(places)
    return int(digits[:i] + digits[i + 1] + digits[i] + digits[i + 2 :])


def _exchange(pairs: Callable[[random.Random], list[tuple[str, str]]]) -> Callable[..., Case]:
    def plant(case: Case, rng: random.Random) -> Case:
        values = _values(case.truth)
        changes: dict[str, str] = {}
        for a, b in pairs(rng):
            changes |= {a: values[b], b: values[a]}
        return replace(case, proposed=_with(case, changes))

    return plant


def _one_column(case: Case, rng: random.Random) -> Case:
    name = _amount_name(rng)
    row, _, column = name.rpartition(".")
    other = f"{row}.{COLUMNS[1 - COLUMNS.index(column)]}"
    return replace(case, proposed=_with(case, {name: _values(case.truth)[other]}))


def _text(name: str, change: Callable[[str, random.Random], str]) -> Callable[..., Case]:
    def plant(case: Case, rng: random.Random) -> Case:
        value = change(_values(case.truth)[name], rng)
        return replace(case, proposed=_with(case, {name: value}))

    return plant


_PLAIN = str.maketrans(
    {
        a: b
        for marked, plain in (
            ("áäčďéíĺľňóôŕřšťúůýžąćęłńśźżöőüű", "aacdeillnoorrstuuyzacelnszzoouu"),
            ("їйґ", "іиг"),
        )
        for lower, bare in zip(marked, plain, strict=True)
        for a, b in ((lower, bare), (lower.upper(), bare.upper()))
    }
)


def _wrong_unit(case: Case, rng: random.Random) -> Case:
    return replace(case, proposed=case.truth.model_copy(update={"unit": 1}))


def _printed_defect(
    names: Callable[[random.Random], dict[str, str]], flagged: tuple[str, ...]
) -> Callable[..., Case]:
    """An error in the document itself, which a faithful extractor repeats."""

    def plant(case: Case, rng: random.Random) -> Case:
        values = _values(case.truth)
        changes = {k: v.format(values[k]) for k, v in names(rng).items()}
        broken = {}
        for name, how in changes.items():
            if how == "digit":
                broken[name] = _other_digit(values[name], rng)
            else:
                broken[name] = str(int(values[name]) + rng.randrange(2, 900))
        truth = _with(case, broken)
        pages = _render(case.country, values | broken)
        return replace(case, pages=pages, truth=truth, proposed=truth, defects=(flagged,))

    return plant


def _column(rows: str) -> tuple[str, ...]:
    return tuple(f"{row}.current" for row in rows.split())


EXTRACTION_ERRORS: dict[str, Callable[..., Case]] = {
    "digit changed": _misread(lambda n, rng: int(_other_digit(str(n), rng))),
    "digits swapped": _misread(_swapped_digits),
    "sign flipped": _misread(lambda n, rng: -n),
    "multiplied by 1000": _misread(lambda n, rng: n * 1000),
    "value from the other year": _one_column,
    "two rows swapped": _exchange(lambda rng: [("bs.001.current", "bs.002.current")]),
    "both years swapped": _exchange(
        lambda rng: [(f"{row}.current", f"{row}.previous") for row in ROWS]
    ),
    "identifier digit changed": _text("identifier", _other_digit),
    "IBAN digit changed": _text("iban", _other_digit),
    "wrong date": _text("statement_date", lambda value, rng: "2025-12-30"),
    "diacritics lost": _text("company_name", lambda value, rng: value.translate(_PLAIN)),
    "wrong unit": _wrong_unit,
}
DOCUMENT_DEFECTS: dict[str, Callable[..., Case]] = {
    "subtotal printed wrong": _printed_defect(
        lambda rng: {"bs.004.current": "sum"}, _column("bs.001 bs.002 bs.003 bs.004 bs.007")
    ),
    "profit printed wrong": _printed_defect(
        lambda rng: {"is.003.current": "sum"}, _column("is.001 is.002 is.003")
    ),
    "identifier printed wrong": _printed_defect(
        lambda rng: {"identifier": "digit"}, ("identifier",)
    ),
    "IBAN printed wrong": _printed_defect(lambda rng: {"iban": "digit"}, ("iban",)),
}
KINDS = (*EXTRACTION_ERRORS, *DOCUMENT_DEFECTS)


def make_case(country: str, kind: str | None, seed: int) -> Case:
    rng = random.Random(f"{seed}/{country}/{kind}")
    case = clean_case(country, rng)
    if kind is None:
        return case
    plant = (EXTRACTION_ERRORS | DOCUMENT_DEFECTS)[kind]
    return replace(plant(case, rng), kind=kind)
