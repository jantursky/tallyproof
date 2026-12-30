import json
import shutil
from pathlib import Path

import pytest
from reportlab.pdfgen.canvas import Canvas

from tallyproof import Document, Extraction, Status, verify
from tallyproof.cli import main
from tallyproof.packs import Pack

EXAMPLES = Path(__file__).parent.parent / "examples"


def write_extraction(path: Path, value: str) -> Path:
    data = {"country": "SK", "fields": [{"name": "a", "type": "amount", "value": value}]}
    path.write_text(json.dumps(data))
    return path


def write_pdf(path: Path, text: str) -> Path:
    canvas = Canvas(str(path), pagesize=(200, 100))
    canvas.setFont("Helvetica", 12)
    if text:
        canvas.drawString(20, 60, text)
    canvas.drawString(20, 30, "v celych eurach" if not text else "v celých eurách")
    canvas.showPage()
    canvas.save()
    return path


def test_cli_exit_codes(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    pdf = str(EXAMPLES / "sk_micro.pdf")
    sample = str(EXAMPLES / "sk_micro.json")
    assert main(["check", sample, "--pdf", pdf]) == 2
    assert "rule_unverified" in capsys.readouterr().out

    missing = write_extraction(tmp_path / "a.json", "123456789")
    assert main(["check", str(missing), "--pdf", pdf]) == 1
    assert "FAIL" in capsys.readouterr().out

    assert main(["check", str(missing), "--json"]) == 2
    assert json.loads(capsys.readouterr().out)["status"] == "unknown"


def test_cli_pass(tmp_path: Path) -> None:
    data = {
        "country": "CZ",
        "fields": [{"name": "c", "type": "company_id", "value": "99999994", "page": 1}],
    }
    extraction = tmp_path / "a.json"
    extraction.write_text(json.dumps(data))
    pdf = write_pdf(tmp_path / "a.pdf", "99999994")
    assert main(["check", str(extraction), "--pdf", str(pdf)]) == 0


@pytest.mark.parametrize("content", [b"not json", b'{"country": "XX", "fields": []}'])
def test_cli_bad_input_is_not_a_verdict(
    tmp_path: Path, content: bytes, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "a.json"
    path.write_bytes(content)
    assert main(["check", str(path)]) == 3
    assert capsys.readouterr().err.startswith("tallyproof:")


def test_cli_broken_pdf(tmp_path: Path) -> None:
    broken = tmp_path / "a.pdf"
    broken.write_bytes(b"%PDF-1.7 nothing")
    extraction = write_extraction(tmp_path / "a.json", "1")
    assert main(["check", str(extraction), "--pdf", str(broken)]) == 3


def test_page_without_text_layer_is_unknown(tmp_path: Path, pack: Pack) -> None:
    canvas = Canvas(str(tmp_path / "scan.pdf"))
    canvas.rect(10, 10, 50, 50, fill=1)
    canvas.showPage()
    canvas.save()
    document = Document.from_pdf(tmp_path / "scan.pdf")
    extraction = Extraction.model_validate(
        {"country": "XX", "fields": [{"name": "a", "type": "amount", "value": "1"}]}
    )
    report = verify(extraction, document, pack=pack)
    assert report.status is Status.UNKNOWN
    assert "unreadable_pages" in [r.reason for r in report.results]


def test_page_limit(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("tallyproof.document._MAX_PAGES", 0)
    with pytest.raises(ValueError, match="more than 0 pages"):
        Document.from_pdf(write_pdf(tmp_path / "a.pdf", "1"))


@pytest.mark.skipif(shutil.which("tesseract") is None, reason="tesseract is not installed")
def test_ocr_reads_a_scan_and_never_fails_on_absence(tmp_path: Path, pack: Pack) -> None:
    pytest.importorskip("pytesseract")
    import pdfplumber

    text = Canvas(str(tmp_path / "text.pdf"), pagesize=(300, 100))
    text.setFont("Helvetica", 24)
    text.drawString(20, 40, "Total 4821")
    text.showPage()
    text.save()
    with pdfplumber.open(tmp_path / "text.pdf") as pdf:
        image = pdf.pages[0].to_image(resolution=200).original
    scan = tmp_path / "scan.pdf"
    image.save(scan, "PDF", resolution=200)

    document = Document.from_pdf(scan, ocr_language="eng")
    assert not document.pages[0].reliable

    def source(value: str) -> str:
        extraction = Extraction.model_validate(
            {"country": "XX", "fields": [{"name": "a", "type": "amount", "value": value}]}
        )
        report = verify(extraction, document, pack=pack)
        return next(r.reason for r in report.results if r.check == "source")

    assert source("4821") == "found"
    assert source("9999") == "unreadable_pages"


def test_usage_error_is_not_unknown() -> None:
    with pytest.raises(SystemExit) as stopped:
        main(["check"])
    assert stopped.value.code == 3


@pytest.mark.parametrize("trick", ["white", "off_page", "image"])
def test_hidden_text_never_passes_or_fails_silently(tmp_path: Path, pack: Pack, trick: str) -> None:
    from reportlab.lib.utils import ImageReader

    canvas = Canvas(str(tmp_path / "a.pdf"), pagesize=(200, 100))
    canvas.drawString(20, 20, "header")
    if trick == "white":
        canvas.setFillGray(1)
        canvas.drawString(20, 60, "4821")
    elif trick == "off_page":
        canvas.drawString(500, 60, "4821")
    else:
        from PIL import Image

        canvas.drawImage(ImageReader(Image.new("RGB", (10, 10))), 0, 0, 200, 90)
    canvas.showPage()
    canvas.save()
    extraction = Extraction.model_validate(
        {"country": "XX", "fields": [{"name": "a", "type": "amount", "value": "4821"}]}
    )
    report = verify(extraction, Document.from_pdf(tmp_path / "a.pdf"), pack=pack)
    assert [r.reason for r in report.results if r.check == "source"] == ["unreadable_pages"]
