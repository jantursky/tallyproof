import io
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from reportlab.pdfgen import canvas

from tallyproof.cli import main
from tallyproof.document import Document
from tallyproof.server.app import create_app

EXAMPLES = Path(__file__).parent.parent / "examples"
HEADERS = {"X-Tallyproof": "1"}
FIELD = "bs.005.current"


@pytest.fixture
def database(tmp_path: Path) -> Path:
    return tmp_path / "review.db"


@pytest.fixture
def client(database: Path) -> TestClient:
    return TestClient(create_app(database), base_url="http://localhost")


def upload(client: TestClient, extraction: bytes | None = None, pdf: bytes | None = None) -> Any:
    files = {
        "pdf": ("../sample.pdf", pdf or (EXAMPLES / "sk_micro.pdf").read_bytes()),
        "extraction": ("e.json", extraction or (EXAMPLES / "sk_micro.json").read_bytes()),
    }
    return client.post("/api/documents", files=files, headers=HEADERS)


def wrong_sample() -> tuple[bytes, str, str]:
    """The sample with one amount off by one, as a model might report it."""
    data = json.loads((EXAMPLES / "sk_micro.json").read_text(encoding="utf-8"))
    field = next(f for f in data["fields"] if f["name"] == FIELD)
    right = field["value"]
    field["value"] = str(int(right) + 1)
    del field["text"]
    return json.dumps(data).encode(), right, field["value"]


def field(view: dict[str, Any], name: str = FIELD) -> dict[str, Any]:
    found: dict[str, Any] = next(f for f in view["fields"] if f["name"] == name)
    return found


def act(
    client: TestClient, action: str, seen: str, value: str | None = None, name: str = FIELD
) -> Any:
    body = {"action": action, "reviewer": "Reviewer One", "seen": seen, "value": value}
    return client.post(f"/api/documents/1/fields/{name}", json=body, headers=HEADERS)


def test_correction_is_checked_again_and_the_model_value_kept(client: TestClient) -> None:
    extraction, right, wrong = wrong_sample()
    view = upload(client, extraction).json()
    assert view["name"] == "sample.pdf"
    assert view["status"] == "fail"
    assert field(view)["status"] == "fail"
    assert len(view["pages"]) == 2

    view = act(client, "correct", wrong, right).json()
    corrected = field(view)
    assert (corrected["value"], corrected["model_value"]) == (right, wrong)
    assert (corrected["status"], corrected["review"]) == ("pass", "corrected")
    assert view["status"] == "unknown"  # the IČO still cannot be checked

    exported = client.get("/api/documents/1/export").json()
    assert next(f for f in exported["fields"] if f["name"] == FIELD)["value"] == right


def test_confirming_never_changes_a_verdict(client: TestClient) -> None:
    extraction, _, wrong = wrong_sample()
    upload(client, extraction)
    confirmed = field(act(client, "confirm", wrong).json())
    assert (confirmed["status"], confirmed["review"]) == ("fail", "confirmed")
    ico = field(client.get("/api/documents/1").json(), "ico")
    view = act(client, "confirm", ico["value"], name="ico").json()
    assert field(view, "ico")["status"] == "unknown"


def test_log_records_every_action_and_detects_tampering(client: TestClient, database: Path) -> None:
    extraction, right, wrong = wrong_sample()
    upload(client, extraction)
    act(client, "correct", wrong, right)
    act(client, "confirm", right)
    log = client.get("/api/documents/1/log").json()
    assert log["intact"]
    assert [e["action"] for e in log["entries"]] == ["upload", "correct", "confirm"]
    assert (log["entries"][1]["old"], log["entries"][1]["new"]) == (wrong, right)

    db = sqlite3.connect(database)
    for statement in (
        "UPDATE events SET new = '0'",
        "DELETE FROM events",
        "UPDATE documents SET name = 'x'",
    ):
        with pytest.raises(sqlite3.IntegrityError):
            db.execute(statement)
    db.execute("DROP TRIGGER events_no_update")
    db.execute("UPDATE events SET new = '0' WHERE action = 'correct'")
    db.commit()
    db.close()
    assert not client.get("/api/documents/1/log").json()["intact"]


@pytest.mark.parametrize(
    ("action", "seen", "value", "code"),
    [
        ("correct", "stale", "1", 409),
        ("correct", None, None, 422),
        ("correct", None, " - ", 422),
        ("correct", None, "same", 422),
    ],
)
def test_bad_review_requests(
    client: TestClient, action: str, seen: str | None, value: str | None, code: int
) -> None:
    current = field(upload(client).json())["value"]
    response = act(client, action, seen or current, current if value == "same" else value)
    assert response.status_code == code
    assert [e["action"] for e in client.get("/api/documents/1/log").json()["entries"]] == ["upload"]


def test_a_correction_that_is_not_a_number_fails_the_checks(client: TestClient) -> None:
    current = field(upload(client).json())["value"]
    assert field(act(client, "correct", current, "abc").json())["status"] != "pass"


def test_changes_need_the_header_and_a_local_host(database: Path, client: TestClient) -> None:
    assert client.post("/api/documents").status_code in (403, 422)
    files = {"pdf": ("a.pdf", b"x"), "extraction": ("e.json", b"{}")}
    assert client.post("/api/documents", files=files).status_code == 403
    remote = TestClient(create_app(database), base_url="http://evil.example")
    assert remote.get("/api/documents").status_code == 400


@pytest.mark.parametrize(
    ("extraction", "pdf"),
    [
        (b"not json", None),
        (b'{"country": "XX", "fields": []}', None),
        (None, b"%PDF-1.7 broken"),
        (b'{"country": "SK", "fields": [{"name": "a", "type": "amount", "value": "1"},'
         b' {"name": "a", "type": "amount", "value": "1"}]}', None),
    ],
)  # fmt: skip
def test_bad_uploads_are_rejected(
    client: TestClient, extraction: bytes | None, pdf: bytes | None
) -> None:
    assert upload(client, extraction, pdf).status_code == 400
    assert client.get("/api/documents").json() == []


def test_oversized_upload(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("tallyproof.server.app.MAX_PDF_BYTES", 10)
    assert upload(client).status_code == 413


def test_list_download_and_missing(client: TestClient) -> None:
    upload(client)
    (summary,) = client.get("/api/documents").json()
    assert (summary["country"], summary["status"]) == ("SK", "unknown")
    assert client.get("/api/documents/1/pdf").content.startswith(b"%PDF")
    for path in ("9", "9/pdf", "9/log", "9/export"):
        assert client.get(f"/api/documents/{path}").status_code == 404
    assert act(client, "confirm", "x", name="nope").status_code == 404


def test_serves_the_built_ui(tmp_path: Path) -> None:
    (tmp_path / "index.html").write_text("<p>ui</p>")
    client = TestClient(create_app(tmp_path / "a.db", tmp_path), base_url="http://localhost")
    assert client.get("/").text == "<p>ui</p>"


def test_serve_command(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    calls: list[dict[str, Any]] = []
    monkeypatch.setattr("uvicorn.run", lambda app, **options: calls.append(options))
    assert main(["serve", "--db", str(tmp_path / "a.db"), "--host", "0.0.0.0"]) == 0
    assert calls == [{"host": "0.0.0.0", "port": 8000}]
    assert "no authentication" in capsys.readouterr().err


def test_a_field_name_with_a_slash_can_be_reviewed(client: TestClient) -> None:
    extraction = b'{"country": "SK", "fields": [{"name": "a/b", "type": "amount", "value": "1"}]}'
    upload(client, extraction)
    assert field(act(client, "confirm", "1", name="a%2Fb").json(), "a/b")["review"] == "confirmed"


def test_confirming_a_correction_keeps_its_author(client: TestClient) -> None:
    extraction, right, wrong = wrong_sample()
    upload(client, extraction)
    act(client, "correct", wrong, right)
    body = {"action": "confirm", "reviewer": "Reviewer Two", "seen": right}
    view = client.post(f"/api/documents/1/fields/{FIELD}", json=body, headers=HEADERS).json()
    assert (field(view)["review"], field(view)["reviewer"]) == ("corrected", "Reviewer One")


@pytest.mark.parametrize("value", ["\u00a0", "\t", "\t-", "1\n2"])
def test_a_blank_correction_never_reaches_the_log(client: TestClient, value: str) -> None:
    current = field(upload(client).json())["value"]
    assert act(client, "correct", current, value).status_code == 422
    assert client.get("/api/documents").status_code == 200
    assert len(client.get("/api/documents/1/log").json()["entries"]) == 1


def test_correcting_back_cannot_drop_a_failed_check(client: TestClient) -> None:
    data = json.loads((EXAMPLES / "sk_micro.json").read_text(encoding="utf-8"))
    right = next(f for f in data["fields"] if f["name"] == FIELD)["value"]
    next(f for f in data["fields"] if f["name"] == FIELD)["text"] = "1"
    assert field(upload(client, json.dumps(data).encode()).json())["status"] == "fail"
    assert act(client, "correct", right, f"{right}.0").status_code == 422
    act(client, "correct", right, "7")
    assert field(act(client, "correct", "7", f"{right}.0").json())["status"] == "fail"


def test_simultaneous_corrections_cannot_both_win(client: TestClient) -> None:
    current = field(upload(client).json())["value"]
    with ThreadPoolExecutor(2) as pool:
        codes = list(pool.map(lambda v: act(client, "correct", current, v).status_code, "12"))
    assert sorted(codes) == [200, 409]


@pytest.mark.parametrize(
    "extraction",
    [
        {"fields": [{"name": "..", "type": "amount", "value": "1"}]},
        {"fields": [{"name": "a\nb", "type": "amount", "value": "1"}]},
        {"fields": [{"name": f"a.{i}", "type": "amount", "value": "1"} for i in range(13)]},
    ],
)
def test_uploads_that_could_not_be_reviewed_or_checked_are_rejected(
    client: TestClient, extraction: dict[str, Any]
) -> None:
    body = json.dumps({"country": "SK", **extraction}).encode()
    assert upload(client, body).status_code == 400


def test_bad_ids_names_and_sizes(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    upload(client)
    assert client.get(f"/api/documents/{2**70}").status_code == 422
    body = b'{"action": "confirm", "reviewer": "a\\ud800", "seen": "99999999"}'
    response = client.post(
        "/api/documents/1/fields/ico",
        content=body,
        headers=HEADERS | {"Content-Type": "application/json"},
    )
    assert 400 <= response.status_code < 500
    chunked = client.post("/api/documents", content=iter([b"x"]), headers=HEADERS)
    assert chunked.status_code == 411
    monkeypatch.setattr("tallyproof.server.app.MAX_PDF_BYTES", -(2**22))
    assert upload(client).status_code == 413


def test_pages_cannot_be_framed(client: TestClient) -> None:
    headers = client.get("/api/documents").headers
    assert headers["X-Frame-Options"] == "DENY"
    assert "frame-ancestors 'none'" in headers["Content-Security-Policy"]


@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
def test_only_the_crop_box_is_read_and_measured(client: TestClient, rotation: int) -> None:
    buffer = io.BytesIO()
    page = canvas.Canvas(buffer, pagesize=(600, 800), invariant=1)
    page.setCropBox((100, 100, 500, 500))
    page.setPageRotation(rotation)
    page.drawString(200, 300, "4242")
    page.drawString(10, 10, "7777")
    page.save()
    pdf = buffer.getvalue()
    document = Document.from_pdf(io.BytesIO(pdf))
    # Upside down text reads backwards; only the text inside the crop box counts.
    assert sorted(document.pages[0].text.strip()) == sorted("4242")
    extraction = b'{"country": "SK", "fields": [{"name": "a", "type": "amount", "value": "1"}]}'
    size = upload(client, extraction, pdf).json()["pages"][0]
    assert (size["width"], size["height"]) == (400, 400)
    box = document.pages[0].lines[0][0].box
    assert box is not None
    assert 0 <= box.x0 < box.x1 <= 400 and 0 <= box.top < box.bottom <= 400
