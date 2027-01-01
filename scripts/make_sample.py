"""Write the synthetic Slovak micro statement used in the quickstart and the tests.

Every name and number is invented. Run: ``uv run python scripts/make_sample.py``.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from tallyproof import Relation, load_pack

ROOT = Path(__file__).resolve().parent.parent
FONT = ROOT / "tests" / "fonts" / "DejaVuSans.ttf"
NAME = "Vzorová Syntetická, s. r. o."
ICO = "99999999"
IBAN = "SK44 9999 0000 0000 0000 0001"
COLUMNS = ("current", "previous")


def amounts(column: str) -> dict[str, int]:
    """Invented leaf values, totals computed from the printed formulas."""
    form = load_pack("SK").forms["sk.uc_muj.statements"]
    totals: dict[str, Relation] = {}
    for relation in form.relations:
        totals.setdefault(relation.total, relation)
    scale = 1 if column == "current" else 2
    values: dict[str, int] = {}

    def value(row: str) -> int:
        if row not in values:
            relation = totals.get(row)
            if relation is None:
                part, number = row.split(".")
                base = 9000 if part == "is" and int(number) <= 7 else 400
                values[row] = (base + 37 * int(number)) // scale
            else:
                values[row] = total(relation)
        return values[row]

    def total(relation: Relation) -> int:
        return sum(value(r) for r in relation.plus) - sum(value(r) for r in relation.minus)

    # Profit is taken from the income statement; cash then balances the sheet.
    del totals["bs.033"]
    profit = next(r for r in form.relations if r.total == "is.038" and r.minus)
    values["bs.033"] = total(profit)
    values["is.038"] = values["bs.033"]
    values["bs.022"] = 0
    liabilities = value("bs.024")
    other_assets = value("bs.002") + value("bs.015") + value("bs.016") + value("bs.017")
    values["bs.022"] = liabilities - other_assets - value("bs.023")
    for relation in form.relations:
        for row in (relation.total, *relation.plus, *relation.minus):
            value(row)
    return values


def printed(number: int) -> str:
    return f"{number:,}".replace(",", " ")


def header(canvas: Canvas, title: str) -> float:
    canvas.setFont("DejaVu", 11)
    canvas.drawString(40, 800, title)
    canvas.setFont("DejaVu", 8)
    canvas.drawString(40, 784, f"{NAME}   IČO: {ICO}   IBAN: {IBAN}")
    canvas.drawString(40, 772, "zostavená k 31. decembra 2025, predchádzajúce k 31. 12. 2024")
    canvas.drawString(40, 760, "Číselné údaje sa uvádzajú v celých eurách.")
    return 736


def table(canvas: Canvas, top: float, rows: Sequence[str], data: list[dict[str, int]]) -> None:
    for index, row in enumerate(rows):
        y = top - 12 * index
        canvas.drawString(40, y, f"riadok {row.split('.')[1]}")
        for column, values in enumerate(data):
            canvas.drawRightString(380 + 120 * column, y, printed(values[row]))


def main(target: Path = ROOT / "examples") -> None:
    pdfmetrics.registerFont(TTFont("DejaVu", str(FONT)))
    data = [amounts(column) for column in COLUMNS]
    target.mkdir(exist_ok=True)

    canvas = Canvas(str(target / "sk_micro.pdf"), pagesize=A4, invariant=1)
    for title, part in (("Súvaha", "bs"), ("Výkaz ziskov a strát", "is")):
        top = header(canvas, title)
        for index, year in enumerate((2025, 2024)):
            canvas.drawRightString(380 + 120 * index, top, str(year))
        top -= 14
        table(canvas, top, sorted(r for r in data[0] if r.startswith(part)), data)
        canvas.showPage()
    canvas.save()

    fields = [
        {"name": "company_name", "type": "text", "value": NAME, "page": 1},
        {"name": "ico", "type": "company_id", "value": ICO, "page": 1},
        {"name": "iban", "type": "iban", "value": IBAN.replace(" ", ""), "page": 1},
    ]
    for row in sorted(data[0]):
        for column, values in zip(COLUMNS, data, strict=True):
            fields.append(
                {
                    "name": f"{row}.{column}",
                    "type": "amount",
                    "value": str(values[row]),
                    "text": printed(values[row]),
                    "page": 1 if row.startswith("bs") else 2,
                }
            )
    extraction = {
        "country": "SK",
        "form": "sk.uc_muj.statements",
        "period": {"end": "2025-12-31", "previous_end": "2024-12-31"},
        "fields": fields,
    }
    text = json.dumps(extraction, ensure_ascii=False, indent=1) + "\n"
    (target / "sk_micro.json").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
