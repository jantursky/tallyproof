"""Optional OCR through Tesseract. Needs the ``ocr`` extra and the tesseract binary."""

from __future__ import annotations

from typing import Any

_DPI = 300


def read_page(page: Any, language: str) -> list[dict[str, Any]]:
    """Words of a rendered pdfplumber page, in PDF points."""
    try:
        import pytesseract
    except ImportError as error:  # pragma: no cover - depends on the installation
        raise RuntimeError('OCR needs the extra: pip install "tallyproof[ocr]"') from error

    image = page.to_image(resolution=_DPI).original
    data = pytesseract.image_to_data(image, lang=language, output_type=pytesseract.Output.DICT)
    scale = 72 / _DPI
    return [
        {
            "text": text.strip(),
            "x0": data["left"][i] * scale,
            "x1": (data["left"][i] + data["width"][i]) * scale,
            "top": data["top"][i] * scale,
            "bottom": (data["top"][i] + data["height"][i]) * scale,
        }
        for i, text in enumerate(data["text"])
        if text.strip()
    ]
