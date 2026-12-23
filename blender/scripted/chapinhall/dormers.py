"""The dormers of the old hall: seven on the yard, two on the court, one in the north, and two small
ones on the roof behind the gable. They are Russ Hall's kind, a shingled box under a little tiled
gable, with panes parted by glazing bars. Pure; the numbers are in roofs.json.
"""

from facade.carved import Side
from facade.masonry import block
from facade.plates import bar
from russhall import dormers


def _bars(line, c, w):
    """The level glazing bars of a dormer's window, which stand on its panes."""
    half, (z0, z1), n, frame = w["wide"] / 2, w["z"], w["lights"], 0.075
    wide, out = (2 * half - (n + 1) * frame) / n, []
    for k in range(n):
        a = c - half + frame + k * (wide + frame)
        for i in range(w["bars"]):
            z = z0 + (z1 - z0) * (i + 1) / (w["bars"] + 1)
            out += block(line, (a + 0.03, a + wide - 0.03), (0.002, 0.05), (z - 0.018, z + 0.018))
    return out


def one(d, side, at, slope, edge, r):
    """A dormer with the numbers `d` as in russhall.dormers.one, and its glazing bars."""
    kind = {**d, "tile": r["tile"], "cap": r["cap"]}
    made = dormers.one(kind, side, at, slope, edge)
    names = {"frame": "dormer_frame", "flashing": "gutter"}
    line, c, trim, sheet = side.line, side.sign * at, [], []
    for way in (1, -1):  # the dark boards under the tiles of the front
        foot, head = (
            (c + way * a, d["ridge"] - 0.1 - d["slope"] * a) for a in (d["half"] - 0.03, 0.02)
        )
        ends = [(*line.at(a, 0.042 - d["overhang"]), z + 0.03) for a, z in (foot, head)]
        trim += bar(ends, 0.045, 0.16)
        # the dark sheet in the valley, as wide as the aerials of 2017 and 2024 show it
        back = (d["ridge"] - edge) / slope, (d["ridge"] - d["slope"] * d["half"] - edge) / slope
        up, down = (
            (*line.at(c + way * a, x + 0.02), edge + slope * (x + 0.02) + 0.055)
            for a, x in zip((0.09, d["half"] - 0.04), back, strict=True)
        )
        sheet += bar([up, down], 0.22, 0.05)
    return [
        *((names.get(key, key), faces) for key, faces in made),
        ("dormer_frame", _bars(line, c, d["window"])),
        ("soffit", trim),
        ("gutter", sheet),
    ]


def made(r):
    """All twelve: (material key, faces) one after the other."""
    d, m, out = r["dormers"], r["main"], []
    (u0, u1), s1, z = m["eave"]["u"], m["eave"]["s"][1], m["eave"]["z"]
    rows = [
        (d["west"]["s"], d["west"]["front"], 180, u1 - d["west"]["front"]),
        (d["east"]["s"], d["east"]["front"], 0, d["east"]["front"] - u0),
        (d["north"]["u"], d["north"]["front"], 90, s1 - d["north"]["front"]),
    ]
    for places, front, heading, inside in rows:
        for at in places:
            out += one(d, Side(front, heading), at, m["slope"], z + m["slope"] * inside, r)
    g, c = r["gable_side_dormers"], r["cross"]
    for way, heading in (("south", 270), ("north", 90)):
        edge = c["ridge"]["z"] - c["slope"] * abs(g[way] - c["ridge"]["s"])
        out += one(g, Side(g[way], heading), g["u"], c["slope"], edge, r)
    return out
