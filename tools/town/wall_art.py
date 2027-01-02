"""Makes the web files of a picture for a wall and of the label beside it.

usage: python tools/town/wall_art.py SOURCE OUT_DIR

SOURCE is the 10th anniversary picture of the Center for Cooperative Media, which Joe gave for this
wall on January 2, 2027. Joe's answer that day on whether the site may show it: "Yes, we
commissioned it, show it" (https://github.com/jamditis/campus-explorer/pull/963). It is © Michael
Hoeweler, not under this repository's license, and not here in its full size. Writes
hoeweler-2022.webp, a smaller one for phones and the label, all without metadata. Needs Pillow and
matplotlib (for its DejaVu fonts)."""

import sys
from pathlib import Path

import matplotlib
from PIL import Image, ImageDraw, ImageFont

HIGH = {"hoeweler-2022.webp": (1536, 80), "hoeweler-2022-small.webp": (768, 74)}  # pixels, quality
LABEL, SHOWN = (1020, 630), (680, 420)  # pixels: 3 for a millimetre as drawn, 2 in the file
PAPER, INK = "#f6f5f1", "#26282b"
# font, pixels, distance to the next line, words. Title and year: the artist's own site,
# michaelhoeweler.com, "Selected Work"
LINES = [
    ("Serif-Bold", 78, 104, "Michael Hoeweler"),
    ("Serif", 46, 92, "Bloomfield, New Jersey"),
    ("Serif-Italic", 44, 92, "10th Anniversary Celebration Art, 2022"),
    ("Serif", 40, 58, "Made for the 10th anniversary of the"),
    ("Serif", 40, 58, "Center for Cooperative Media"),
]


def label():
    fonts = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
    sheet = Image.new("RGB", LABEL, PAPER)
    pen, y = ImageDraw.Draw(sheet), 92
    for face, size, step, words in LINES:
        font = ImageFont.truetype(str(fonts / f"DejaVu{face}.ttf"), size)
        pen.text((60, y), words, INK, font=font)
        if pen.textlength(words, font) > LABEL[0] - 90:
            raise SystemExit(f"too long for the label: {words}")
        y += step
    return sheet.resize(SHOWN, Image.LANCZOS)


def main():
    source, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    art = Image.open(source).convert("RGB")
    for name, (high, quality) in HIGH.items():
        size = round(art.width * high / art.height), high
        art.resize(size, Image.LANCZOS).save(out / name, quality=quality, method=6)
    label().save(out / "hoeweler-2022-label.webp", quality=82, method=6)


if __name__ == "__main__":
    main()
