"""Precompute the data of the static demo with the real review service.

The demo has no server, so every state a visitor can reach is checked here.
Run: ``uv run python scripts/make_demo.py``.
"""

from __future__ import annotations

import json
import tempfile
from itertools import combinations
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from tallyproof.server.app import create_app

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "web" / "demo" / "data.json"
HEADERS = {"X-Tallyproof": "1"}
# Two planted mistakes of an extractor: the field, what it claims, what is printed.
PLANTED = (
    ("bs.003.current", "512", "511"),
    ("iban", "SK4499990000000000000002", "SK4499990000000000000001"),
)


def extraction() -> dict[str, Any]:
    data: dict[str, Any] = json.loads(
        (ROOT / "examples" / "sk_micro.json").read_text(encoding="utf-8")
    )
    for field in data["fields"]:
        for name, claimed, printed in PLANTED:
            if field["name"] == name:
                assert field["value"] == printed
                field["value"] = claimed
                field.pop("text", None)
    return data


def build() -> dict[str, Any]:
    original = extraction()
    pdf = (ROOT / "examples" / "sk_micro.pdf").read_bytes()
    views = {}
    with tempfile.TemporaryDirectory() as folder:
        for size in range(len(PLANTED) + 1):
            for number, chosen in enumerate(combinations(PLANTED, size)):
                database = Path(folder) / f"{size}-{number}.db"
                client = TestClient(create_app(database), base_url="http://localhost")
                view = client.post(
                    "/api/documents",
                    files={
                        "pdf": ("sk_micro.pdf", pdf),
                        "extraction": ("sk_micro.json", json.dumps(original).encode()),
                    },
                    headers=HEADERS,
                ).json()
                for name, claimed, printed in chosen:
                    view = client.post(
                        f"/api/documents/1/fields/{name}",
                        json={
                            "action": "correct",
                            "reviewer": "Demo",
                            "value": printed,
                            "seen": claimed,
                        },
                        headers=HEADERS,
                    ).json()
                # Who reviewed what is filled in by the browser.
                view["created_at"] = "2026-01-01T00:00:00+00:00"
                for field in view["fields"]:
                    field.update(review="open", reviewer=None)
                views[",".join(name for name, _, _ in chosen)] = view
    return {
        "corrections": {name: printed for name, _, printed in PLANTED},
        "extraction": original,
        "views": views,
    }


if __name__ == "__main__":
    TARGET.write_text(
        json.dumps(build(), ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8"
    )
