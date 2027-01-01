"""Invented Czech invoices with planted errors. Every name and number is made up.

Two kinds of error: the extractor misreads a correct invoice, or the invoice
itself is wrong and was read faithfully.
"""

from __future__ import annotations

import random
from collections.abc import Callable
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal

from stdnum.iso7064 import mod_97_10

from ..model import ExtractedField, Extraction, FieldType
from ..packs.cz_invoice import valid_account
from .run import Tally, score
from .synthetic import Case, _identifier

_BANK = "9999"  # not a bank, so no made-up account can be somebody's
_AMOUNTS = tuple(
    [f"vat{n}_{part}" for n in (1, 2) for part in ("base", "tax", "total")]
    + ["total_base", "total_tax", "total"]
)
_IDS = ("supplier_ico", "supplier_dic", "customer_ico", "customer_dic")
_DATES = ("issue_date", "supply_date", "due_date")


def _account(rng: random.Random) -> str:
    while True:
        number = f"99999{rng.randrange(100000):05d}"
        if valid_account("", number):
            return f"{number}/{_BANK}"


def _iban(account: str) -> str:
    number, bank = account.split("/")
    body = bank + number.zfill(16)
    return f"CZ{mod_97_10.calc_check_digits(body + '1235')}{body}"  # C = 12, Z = 35


def _values(rng: random.Random) -> dict[str, str]:
    """A correct invoice with one line at each rate."""
    issued = date(2027, 1, 1) + timedelta(days=rng.randrange(300))
    supplier, customer = _identifier("CZ", rng), _identifier("CZ", rng)
    while customer == supplier:
        customer = _identifier("CZ", rng)
    account = _account(rng)
    values = {
        "supplier_ico": supplier,
        "supplier_dic": f"CZ{supplier}",
        "customer_ico": customer,
        "customer_dic": f"CZ{customer}",
        "issue_date": issued.isoformat(),
        "supply_date": (issued - timedelta(days=rng.randrange(1, 10))).isoformat(),
        "due_date": (issued + timedelta(days=14)).isoformat(),
        "variable_symbol": f"{issued.year}{rng.randrange(1000000):06d}",
        "account": account,
        "iban": _iban(account),
        "vat1_rate": "21",
        "vat2_rate": "12",
    }
    for line in (1, 2):
        base = Decimal(rng.randrange(1000, 90000)) + Decimal(rng.randrange(100)) / 100
        tax = (base * Decimal(values[f"vat{line}_rate"]) / 100).quantize(Decimal("0.01"))
        values |= {f"vat{line}_base": f"{base:.2f}", f"vat{line}_tax": f"{tax:.2f}"}
    return _add_up(values)


def _add_up(values: dict[str, str]) -> dict[str, str]:
    for line in (1, 2):
        total = Decimal(values[f"vat{line}_base"]) + Decimal(values[f"vat{line}_tax"])
        values[f"vat{line}_total"] = f"{total:.2f}"
    for part in ("base", "tax"):
        total = Decimal(values[f"vat1_{part}"]) + Decimal(values[f"vat2_{part}"])
        values[f"total_{part}"] = f"{total:.2f}"
    values["total"] = f"{Decimal(values['total_base']) + Decimal(values['total_tax']):.2f}"
    return values


def _printed(name: str, value: str) -> str:
    if name in _AMOUNTS:
        return f"{Decimal(value):,.2f}".replace(",", " ").replace(".", ",")
    if name in _DATES:
        return date.fromisoformat(value).strftime("%d. %m. %Y")
    return value


def _page(values: dict[str, str]) -> str:
    v = {name: _printed(name, value) for name, value in values.items()}
    lines = [
        "Faktura - daňový doklad",
        f"Dodavatel  IČO: {v['supplier_ico']}  DIČ: {v['supplier_dic']}",
        f"Odběratel  IČO: {v['customer_ico']}  DIČ: {v['customer_dic']}",
        f"Datum vystavení  {v['issue_date']}",
        f"Datum zdanitelného plnění  {v['supply_date']}",
        f"Datum splatnosti  {v['due_date']}",
        f"Variabilní symbol  {v['variable_symbol']}",
        f"Číslo účtu  {v['account']}",
        f"IBAN  {v['iban']}",
        "Sazba  Základ daně  DPH  Celkem",
        *(
            f"{v[f'vat{n}_rate']} %  {v[f'vat{n}_base']}  {v[f'vat{n}_tax']}  {v[f'vat{n}_total']}"
            for n in (1, 2)
        ),
        f"Celkem  {v['total_base']}  {v['total_tax']}  {v['total']} Kč",
    ]
    return "\n".join(lines)


def _type(name: str) -> FieldType:
    if name in _AMOUNTS or name.endswith("_rate"):
        return "amount"
    if name in _DATES:
        return "date"
    if name.endswith("_ico"):
        return "company_id"
    if name.endswith("_dic"):
        return "vat_id"
    return "iban" if name == "iban" else "text"


def extraction(values: dict[str, str]) -> Extraction:
    fields = tuple(
        ExtractedField(
            name=name,
            type=_type(name),
            value=value,
            text=_printed(name, value) if _type(name) in ("amount", "date") else None,
        )
        for name, value in values.items()
    )
    return Extraction(country="CZ", form="cz.invoice", fields=fields)


def _digit(text: str, rng: random.Random) -> str:
    """One digit replaced by another, never the leading one."""
    index = rng.choice([i for i, c in enumerate(text) if c.isdecimal() and i > 0])
    other = rng.choice([d for d in "0123456789" if d != text[index]])
    return text[:index] + other + text[index + 1 :]


def _swap(values: dict[str, str], a: str, b: str) -> dict[str, str]:
    return values | {a: values[b], b: values[a]}


Change = Callable[[dict[str, str], random.Random], dict[str, str]]

MISREAD: dict[str, Change] = {
    "digit changed in a tax": lambda v, r: v | {"vat1_tax": _digit(v["vat1_tax"], r)},
    "base and tax swapped": lambda v, _: _swap(v, "vat1_base", "vat1_tax"),
    "bases of the two rates swapped": lambda v, _: _swap(v, "vat1_base", "vat2_base"),
    "rate of the other line": lambda v, _: v | {"vat1_rate": v["vat2_rate"]},
    "supplier and customer swapped": lambda v, _: _swap(v, "supplier_ico", "customer_ico"),
    "issue and due date swapped": lambda v, _: _swap(v, "issue_date", "due_date"),
    "digit changed in variable symbol": lambda v, r: (
        v | {"variable_symbol": _digit(v["variable_symbol"], r)}
    ),
    "digit changed in account number": lambda v, r: v | {"account": _digit(v["account"], r)},
}


def _wrong_tax(v: dict[str, str], _: random.Random) -> dict[str, str]:
    return _add_up(v | {"vat1_tax": f"{Decimal(v['vat1_tax']) + 100:.2f}"})


def _old_rate(v: dict[str, str], _: random.Random) -> dict[str, str]:
    tax = (Decimal(v["vat2_base"]) * 15 / 100).quantize(Decimal("0.01"))
    return _add_up(v | {"vat2_rate": "15", "vat2_tax": f"{tax:.2f}"})


def _bad_account(v: dict[str, str], rng: random.Random) -> dict[str, str]:
    number, bank = v["account"].split("/")
    while valid_account("", number):
        number = _digit(number, rng)
    return v | {"account": f"{number}/{bank}", "iban": _iban(f"{number}/{bank}")}


def _other_iban(v: dict[str, str], rng: random.Random) -> dict[str, str]:
    account = v["account"]
    while account == v["account"]:
        account = _account(rng)
    return v | {"iban": _iban(account)}


def _bad_ico(v: dict[str, str], _: random.Random) -> dict[str, str]:
    number = v["supplier_ico"]
    wrong = number[:-1] + str((int(number[-1]) + 1) % 10)
    return v | {"supplier_ico": wrong, "supplier_dic": f"CZ{wrong}"}


# The change, and the fields a reviewer should be sent to.
DEFECTS: dict[str, tuple[Change, tuple[str, ...]]] = {
    "wrong tax on the invoice": (_wrong_tax, ("vat1_tax",)),
    "rate no longer in force": (_old_rate, ("vat2_rate",)),
    "total does not add up": (
        lambda v, _: v | {"total": f"{Decimal(v['total']) + 10:.2f}"},
        ("total",),
    ),
    "invalid account number": (_bad_account, ("account",)),
    "IBAN of another account": (_other_iban, ("iban",)),
    "invalid IČO": (_bad_ico, ("supplier_ico",)),
}


def make(kind: str | None, seed: int) -> Case:
    rng = random.Random(f"invoice/{seed}/{kind}")
    values = _values(rng)
    defects: tuple[tuple[str, ...], ...] = ()
    if kind in DEFECTS:
        change, names = DEFECTS[kind]
        values, defects = change(values, rng), (names,)
    truth = extraction(values)
    case = Case("CZ", kind, (_page(values),), truth, defects)
    if kind in MISREAD:
        case = replace(case, proposed=extraction(MISREAD[kind](values, rng)))
    return case


def run(documents: int = 5, seed: int = 1) -> dict[str, Tally]:
    """Tallies by planted error."""
    results: dict[str, Tally] = {}
    for kind in (None, *MISREAD, *DEFECTS):
        total = results.setdefault(kind or "clean", Tally())
        for number in range(documents):
            case = make(kind, seed + number)
            total.add(score(case, case.proposed))
    return results


def markdown(results: dict[str, Tally]) -> str:
    lines = [
        "| invoice | errors | fail | sent to review | missed | false alarms | unknown rate |",
        "|---" * 7 + "|",
    ]
    total = Tally()
    for tally in results.values():
        total.add(tally)
    for key, t in [*results.items(), ("all", total)]:
        unsure = f"{100 * t.unsure / t.correct:.1f} %" if t.correct else "-"
        cells = (key, t.errors, t.failed, t.unknown, t.missed, t.false_alarms, unsure)
        lines.append("| " + " | ".join(map(str, cells)) + " |")
    return "\n".join(lines)
