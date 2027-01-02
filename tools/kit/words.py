"""The sheet of words of the street kit: one picture with the name of every street that a town's
signs show and with the license plates of its cars. A prop says where it has room for words
(`Shape.words`), a square says which name stands there (tools/town/props.py), and the viewer writes
all of them in one draw (viewer/props.js).

The names are the map's (OpenStreetMap, ODbL: tools/town/*/streets.json), shortened as signs do.
The plates are made up: six characters in an order that New Jersey does not give out.

usage: python tools/kit/words.py models/kit/words.webp viewer/words.json
"""

import hashlib
import json
import random
import re
import sys
from pathlib import Path

import matplotlib
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE), str(HERE / "kinds")]
from signs import line  # noqa: E402

NAME, PLATE, WIDE = (256, 56), (128, 64), 1024  # pixels: a name's cell, a plate's, the sheet
PLATES, FINE, EDGE = 64, 4, 6  # how many plates; points drawn for each pixel; pixels left free
SHORT = {"Street": "St", "Avenue": "Ave", "Place": "Pl", "Road": "Rd", "Terrace": "Ter",
         "Drive": "Dr", "Plaza": "Plz", "Lane": "Ln", "Court": "Ct", "Boulevard": "Blvd",
         "North": "N", "South": "S", "East": "E", "West": "W"}  # fmt: skip
FACE = Path(matplotlib.get_data_path(), "fonts/ttf/DejaVuSans-Bold.ttf")  # free, see CREDITS.md
NARROW = 0.84  # the letters of a name sign beside those of the face


def short(name):
    """A street's name as its sign has it: "John F. Kennedy Drive North" is J F Kennedy Dr N."""
    first, *rest = name.replace(".", "").split()
    if len(rest) > 2 and len(rest[0]) == 1:
        first = first[0]
    return " ".join([first, *(SHORT.get(w, w) for w in rest)])


def name_on(sheet, box, text, foot=0.24, high=0.6):
    """A street's name in capitals and small letters, its capitals `high` and its foot `foot` in
    shares of the cell."""
    x, y, w, h = box
    font = ImageFont.truetype(str(FACE), round(high * h * FINE / 0.729))
    x0, _, x1, _ = font.getbbox(text, anchor="ls")
    big = Image.new("L", (x1 - x0 + 2 * FINE, h * FINE))
    ImageDraw.Draw(big).text((FINE - x0, (1 - foot) * h * FINE), text, 255, font, "ls")
    wide = min(w - 2 * EDGE, round(big.width / FINE * NARROW))
    small = big.resize((wide, h), Image.Resampling.BOX)
    sheet.paste(small, (x + (w - wide) // 2, y))


def plates():
    """Six characters each: a digit, two letters, a digit, a letter, a digit. No letter that reads
    as a digit, and no state's common order."""
    dice, letters, out = random.Random(782), "ABCDEFGHJKLMNPRSTUVWXYZ", []
    while len(out) < PLATES:
        a, b, c = (dice.choice(letters) for _ in range(3))
        d, e, f = (dice.choice("23456789") for _ in range(3))
        if a not in "AEU" and b not in "AEU":  # and no word
            out.append(f"{d}{a}{b}{e}{c}{f}")
    return out


def write(sheet, box, rows):
    """`rows` [(text, foot, height, stroke)] in shares of the cell, each as wide as it comes and
    drawn in where the cell is narrower."""
    x, y, w, h = box
    big = Image.new("L", (w * FINE, h * FINE))
    pen = ImageDraw.Draw(big)
    for text, foot, high, stroke in rows:
        shapes = line(text, 0, high * h, 6, t=stroke, gap=0.16)
        half = max(abs(p) for o in shapes for p, _ in o)
        k = min(1, (w / 2 - EDGE) / half)
        for o in shapes:
            pen.polygon([((w / 2 + p * k) * FINE, (h * (1 - foot) - q) * FINE) for p, q in o],
                        fill=255)  # fmt: skip
    sheet.paste(big.resize((w, h), Image.Resampling.BOX), (x, y))


def names():
    """Every name in the towns' maps of streets."""
    found = (json.loads(f.read_text())["streets"] for f in
             sorted((HERE.parent / "town").glob("*/streets.json")))  # fmt: skip
    return sorted({s["name"] for rows in found for s in rows if s["name"]})


def main(picture, table):
    streets, cars = names(), plates()
    across, beside = WIDE // NAME[0], WIDE // PLATE[0]
    top = -(-len(streets) // across) * NAME[1]
    sheet = Image.new("L", (WIDE, top + -(-len(cars) // beside) * PLATE[1]))
    at, tags = {}, []
    for i, name in enumerate(streets):
        at[name] = [i % across * NAME[0], i // across * NAME[1], *NAME]
        name_on(sheet, at[name], short(name))
    for i, text in enumerate(cars):
        tags.append([i % beside * PLATE[0], top + i // beside * PLATE[1], *PLATE])
        write(sheet, tags[-1], [("NEW JERSEY", 0.8, 0.13, 0.16), (text, 0.17, 0.52, 0.15)])
    sheet = sheet.point(lambda v: round(v / 17) * 17)  # 16 greys: a third less to load
    sheet.convert("RGB").save(picture, lossless=True, method=6)
    data = Path(picture).read_bytes()
    about = (
        "The words of the street kit, written by tools/kit/words.py: where each street's name "
        "(OpenStreetMap, ODbL) and each made-up license plate stands on the sheet, in pixels: "
        "x, y, width, height"
    )
    out = {"about": about, "file": Path(picture).name, "bytes": len(data)}
    out |= {"sha256": hashlib.sha256(data).hexdigest(), "size": list(sheet.size)}
    text = json.dumps(out | {"names": at, "plates": tags}, indent=1, ensure_ascii=False)
    four = r"\[\s+(\d+),\s+(\d+)(?:,\s+(\d+),\s+(\d+))?\s+\]"
    flat = re.sub(four, lambda m: f"[{', '.join(v for v in m.groups() if v)}]", text)
    Path(table).write_text(flat + "\n")
    print(f"{picture}: {len(data)} bytes, {sheet.size}, {len(at)} names, {len(tags)} plates")


if __name__ == "__main__":
    main(*sys.argv[1:3])
