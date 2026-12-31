"""Draw the synthetic statements as page images, as a scanner would deliver them.

The images are for a model to read. The checks keep the exact text of the page,
so the run shows whether they catch what the model misread, not how good an OCR is.
"""

from __future__ import annotations

import io
import random
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .synthetic import Case

LEVELS = ("light", "heavy")
_FONT = Path(__file__).parent / "fonts" / "DejaVuSans.ttf"
_SIZE = (1240, 1754)  # A4 at 150 dots per inch
# Heading of the column of note numbers, which a reader must not take for an amount.
_NOTES = {"SK": "Pozn.", "CZ": "Pozn.", "PL": "Nota", "DE": "Anhang", "HU": "Megj.", "UA": "Прим."}
_STAMPS = {
    "SK": "ÚČTOVNÉ ODDELENIE",
    "CZ": "ÚČETNÍ ODDĚLENÍ",
    "PL": "DZIAŁ KSIĘGOWY",
    "DE": "BUCHHALTUNG",
    "HU": "KÖNYVELÉS",
    "UA": "БУХГАЛТЕРІЯ",
}
# Left edges of the row code, label and note, then right edges of the two amounts.
_CODE, _LABEL, _NOTE, _CURRENT, _PREVIOUS = 90, 210, 700, 960, 1150
_ROW = 58


@dataclass(frozen=True)
class _Level:
    ink: int
    scale: float
    skew: float
    blur: float
    noise: float
    quality: int
    stamped: bool


_SETTINGS = {
    "light": _Level(ink=20, scale=1.0, skew=0.5, blur=0.0, noise=0.05, quality=75, stamped=False),
    "heavy": _Level(ink=75, scale=0.6, skew=1.6, blur=0.5, noise=0.13, quality=35, stamped=True),
}


def _draw(country: str, text: str, ink: int) -> tuple[Image.Image, list[int]]:
    """One clean page and the heights of its table rows."""
    page = Image.new("L", _SIZE, 255)
    draw = ImageDraw.Draw(page)
    large, normal = ImageFont.truetype(_FONT, 40), ImageFont.truetype(_FONT, 24)
    title, *lines = text.splitlines()
    draw.text((_CODE, 90), title, font=large, fill=ink)
    rows = [line.split("    ") for line in lines if line[:3] in ("bs.", "is.")]
    header = [line for line in lines if line[:3] not in ("bs.", "is.")]
    for index, line in enumerate(header):
        draw.text((_CODE, 175 + 38 * index), line.replace("    ", "   "), font=normal, fill=ink)

    top = 175 + 38 * len(header) + 40
    draw.text((_NOTE, top), _NOTES[country], font=normal, fill=ink)
    draw.text((_CURRENT, top), "2025", font=normal, fill=ink, anchor="ra")
    draw.text((_PREVIOUS, top), "2024", font=normal, fill=ink, anchor="ra")
    heights = []
    for index, (code, label, current, previous) in enumerate(rows):
        y = top + _ROW * (index + 1)
        heights.append(y)
        draw.line((_CODE - 10, y - 14, _PREVIOUS + 10, y - 14), fill=150)
        draw.text((_CODE, y), code, font=normal, fill=ink)
        draw.text((_LABEL, y), label, font=normal, fill=ink)
        draw.text((_NOTE + 20, y), str(3 + index * 2), font=normal, fill=ink)
        draw.text((_CURRENT, y), current, font=normal, fill=ink, anchor="ra")
        draw.text((_PREVIOUS, y), previous, font=normal, fill=ink, anchor="ra")
    bottom = top + _ROW * (len(rows) + 1) - 14
    for x in (_CODE - 10, _LABEL - 15, _NOTE - 15, _NOTE + 90, _CURRENT + 15, _PREVIOUS + 10):
        draw.line((x, top - 14, x, bottom), fill=150)
    draw.line((_CODE - 10, bottom, _PREVIOUS + 10, bottom), fill=150)
    return page, heights


def _stamp(page: Image.Image, country: str, heights: list[int], rng: random.Random) -> None:
    """A round stamp and a signature across the amounts, as on a signed statement."""
    mark = Image.new("L", (380, 380), 0)
    draw = ImageDraw.Draw(mark)
    draw.ellipse((10, 10, 370, 370), outline=150, width=9)
    draw.ellipse((55, 55, 325, 325), outline=150, width=4)
    font = ImageFont.truetype(_FONT, 26)
    draw.text((190, 160), _STAMPS[country], font=font, fill=150, anchor="mm")
    draw.text((190, 215), "* 99 *", font=font, fill=150, anchor="mm")
    mark = mark.rotate(rng.uniform(-30, 30))
    corner = (rng.randrange(720, 850), rng.choice(heights) - 190)
    page.paste(Image.new("L", mark.size, 60), corner, mark)

    pen = ImageDraw.Draw(page)
    x, y = rng.randrange(620, 760), rng.choice(heights) + 10
    points = [(x + 18 * i, y + rng.randrange(-28, 29)) for i in range(20)]
    pen.line(points, fill=55, width=3, joint="curve")


def _scan(page: Image.Image, level: _Level, rng: random.Random) -> Image.Image:
    page = page.rotate(
        rng.uniform(-level.skew, level.skew), Image.Resampling.BICUBIC, fillcolor=255
    )
    size = (round(page.width * level.scale), round(page.height * level.scale))
    page = page.resize(size, Image.Resampling.BILINEAR)
    if level.blur:
        page = page.filter(ImageFilter.GaussianBlur(level.blur))
    grain = Image.frombytes("L", size, rng.randbytes(size[0] * size[1]))
    page = Image.blend(page, grain, level.noise)
    compressed = io.BytesIO()
    page.save(compressed, "JPEG", quality=level.quality)
    return Image.open(compressed).convert("L")


def write_pages(case: Case, level: str, folder: Path, name: str) -> tuple[Path, ...]:
    """The pages of a case as PNG files. The same case always gives the same images."""
    settings = _SETTINGS[level]
    paths = []
    for number, text in enumerate(case.pages, start=1):
        rng = random.Random("/".join((level, case.country, text)))
        page, heights = _draw(case.country, text, settings.ink)
        if settings.stamped:
            _stamp(page, case.country, heights, rng)
        path = folder / f"{name}-{number}.png"
        _scan(page, settings, rng).save(path)
        paths.append(path.resolve())
    return tuple(paths)
