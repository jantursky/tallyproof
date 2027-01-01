"""Draw the sample statement of the static demo and precompute its data.

The demo has no server, so every state a visitor can reach is checked here with
the real review service. Every name and number is invented, and the row names are
illustrations, not those of an official form. Run: ``uv run python scripts/make_demo.py``.
"""

from __future__ import annotations

import json
import tempfile
from itertools import combinations
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from tallyproof.server.app import create_app

ROOT = Path(__file__).resolve().parent.parent
FOLDER = ROOT / "web" / "demo"
TARGET = FOLDER / "data.json"
SAMPLE = FOLDER / "sample_statement.pdf"
FONT = ROOT / "tests" / "fonts" / "DejaVuSans.ttf"
HEADERS = {"X-Tallyproof": "1"}
NAME = "Vzorová Syntetická, s. r. o."
ICO = "99999999"
IBAN = "SK44 9999 0000 0000 0000 0001"
YEARS = {"current": 2025, "previous": 2024}
# Row number, name on the page, name in the demo, current and previous amount.
ROWS = (
    ("001", "Neobežný majetok", "Non-current assets", 62952, 31470),
    ("002", "Zásoby", "Inventories", 6375, 3185),
    ("003", "Peniaze", "Cash", 511, 255),
    ("004", "Majetok spolu", "Total assets", 69838, 34910),
    ("005", "Vlastné imanie", "Equity", 40210, 20100),
    ("006", "Záväzky", "Liabilities", 29628, 14810),
    ("007", "Vlastné imanie a záväzky", "Equity and liabilities", 69838, 34910),
)
RELATIONS = (
    {"total": "004", "plus": ["001", "002", "003"], "label": "Total assets"},
    {"total": "007", "plus": ["005", "006"], "label": "Equity and liabilities"},
    {"total": "007", "plus": ["004"], "label": "Balance of the sheet"},
)
# Two planted mistakes of an extractor: the field, what it claims, what is printed.
PLANTED = (
    ("003.current", "512", "511"),
    ("iban", "SK4499990000000000000002", IBAN.replace(" ", "")),
)


def printed(number: int) -> str:
    return f"{number:,}".replace(",", " ")


def draw(target: Path) -> None:
    pdfmetrics.registerFont(TTFont("DejaVu", str(FONT)))
    canvas = Canvas(str(target), pagesize=A4, invariant=1)
    canvas.setFont("DejaVu", 22)
    canvas.drawString(48, 776, "Súvaha")
    canvas.setFont("DejaVu", 11)
    canvas.drawString(48, 752, f"{NAME}   IČO: {ICO}")
    canvas.drawString(48, 735, f"IBAN: {IBAN}")
    canvas.drawString(
        48, 718, "Vymyslený ukážkový výkaz. Číselné údaje sa uvádzajú v celých eurách."
    )
    columns = (444, 547)
    canvas.setFont("DejaVu", 10)
    canvas.drawString(48, 676, "Riadok")
    canvas.drawString(104, 676, "Položka")
    for x, year in zip(columns, YEARS.values(), strict=True):
        canvas.drawRightString(x, 676, str(year))
    canvas.line(48, 668, 547, 668)
    canvas.setFont("DejaVu", 13)
    for index, (row, name, _, *amounts) in enumerate(ROWS):
        y = 644 - 32 * index
        canvas.drawString(48, y, row)
        canvas.drawString(104, y, name)
        for x, amount in zip(columns, amounts, strict=True):
            canvas.drawRightString(x, y, printed(amount))
    canvas.showPage()
    canvas.save()


def extraction() -> dict[str, Any]:
    fields: list[dict[str, Any]] = [
        {"name": "company_name", "type": "text", "value": NAME, "page": 1},
        {"name": "ico", "type": "company_id", "value": ICO, "page": 1},
        {"name": "iban", "type": "iban", "value": IBAN.replace(" ", ""), "page": 1},
    ]
    for row, _, _, *amounts in ROWS:
        for column, amount in zip(YEARS, amounts, strict=True):
            fields.append(
                {
                    "name": f"{row}.{column}",
                    "type": "amount",
                    "value": str(amount),
                    "text": printed(amount),
                    "page": 1,
                }
            )
    for field in fields:
        for name, claimed, correct in PLANTED:
            if field["name"] == name:
                assert field["value"] == correct
                field["value"] = claimed
                field.pop("text", None)
    columns = {column: str(year) for column, year in YEARS.items()}
    return {
        "country": "SK",
        "unit": 1,
        "columns": columns,
        "relations": list(RELATIONS),
        "fields": fields,
    }


def labels() -> dict[str, str]:
    names = {"company_name": "Company name", "ico": "Company ID (IČO)", "iban": "IBAN"}
    for row, _, label, *_ in ROWS:
        for column, year in YEARS.items():
            names[f"{row}.{column}"] = f"{label}, {year} · row {row}"
    return names


def build() -> dict[str, Any]:
    original = extraction()
    views = {}
    with tempfile.TemporaryDirectory() as folder:
        sample = Path(folder) / SAMPLE.name
        draw(sample)
        pdf = sample.read_bytes()
        for size in range(len(PLANTED) + 1):
            for number, chosen in enumerate(combinations(PLANTED, size)):
                database = Path(folder) / f"{size}-{number}.db"
                client = TestClient(create_app(database), base_url="http://localhost")
                view = client.post(
                    "/api/documents",
                    files={
                        "pdf": (SAMPLE.name, pdf),
                        "extraction": ("sample_statement.json", json.dumps(original).encode()),
                    },
                    headers=HEADERS,
                ).json()
                for name, claimed, correct in chosen:
                    view = client.post(
                        f"/api/documents/1/fields/{name}",
                        json={
                            "action": "correct",
                            "reviewer": "Demo",
                            "value": correct,
                            "seen": claimed,
                        },
                        headers=HEADERS,
                    ).json()
                # Who reviewed what is filled in by the browser.
                view["created_at"] = "2026-01-01T00:00:00+00:00"
                for field in view["fields"]:
                    field.update(review="open", reviewer=None)
                views[",".join(name for name, _, _ in chosen)] = view
    corrections = {name: correct for name, _, correct in PLANTED}
    # Where each right value is printed, as the library finds it once corrected.
    evidence = {
        name: [
            item
            for result in views[",".join(corrections)]["results"]
            if result["check"] == "source" and name in result["fields"]
            for item in result["evidence"]
        ]
        for name in corrections
    }
    return {
        "corrections": corrections,
        "evidence": evidence,
        "labels": labels(),
        "extraction": original,
        "views": views,
    }


if __name__ == "__main__":
    draw(SAMPLE)
    TARGET.write_text(
        json.dumps(build(), ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8"
    )
