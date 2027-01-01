"""The type of the cards (viewer/card-type.js): two small WOFF2 files, without hints.

They hold only the letters of `TEXT` and `DISPLAY`.

usage: python tools/kit/fonts.py SOURCES models/kit/fonts viewer/card-type.json
needs: pip install fonttools brotli
SOURCES holds Besley[wght].ttf and AbrilFatface-Regular.ttf of
https://github.com/google/fonts (ofl/besley, ofl/abrilfatface). The files get names of our own, as
the licence of Abril Fatface asks of a changed copy. tests/cards.test.mjs checks that the cards use
no other letter.
"""

import hashlib
import json
import string
import sys
from pathlib import Path

from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

MARKS = "·–‘’“”"  # middle dot, en dash, quotation marks
TEXT = string.ascii_letters + string.digits + string.punctuation + " ½é" + MARKS
DISPLAY = string.ascii_letters + string.digits + " &'(),-./:" + "’é"
FONTS = [
    ("card-text", "Besley[wght].ttf", "Card Text", TEXT, {"wght": (400, 700)}, "400 700"),
    ("card-display", "AbrilFatface-Regular.ttf", "Card Display", DISPLAY, None, "400"),
]


def build(source: Path, name: str, letters: str, axes: dict | None) -> TTFont:
    font = TTFont(source, recalcTimestamp=False)
    options = Options(hinting=False, notdef_outline=True)
    options.layout_features = ["kern", "liga", "mark"]
    options.name_IDs = [0, 1, 2, 4, 6, 13, 14]
    subset = Subsetter(options)
    subset.populate(text=letters)
    subset.subset(font)
    if axes:
        font = instantiateVariableFont(font, axes)
    for record in font["name"].names:
        if record.nameID in (1, 4, 6):
            record.string = name.replace(" ", "") if record.nameID == 6 else name
    font.flavor = "woff2"
    return font


def main() -> None:
    sources, out, table = (Path(a) for a in sys.argv[1:4])
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for stem, source, family, letters, axes, weight in FONTS:
        path = out / f"{stem}.woff2"
        build(sources / source, family, letters, axes).save(path)
        data = path.read_bytes()
        row = {"file": path.name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
        rows.append(row | {"family": family, "weight": weight, "letters": letters})
        print(f"{path}: {len(data)} bytes")
    table.write_text(json.dumps({"fonts": rows}, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
