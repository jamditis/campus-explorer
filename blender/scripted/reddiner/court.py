"""The tables with red parasols on the brick court west of the diner.

Pure: a face is a ring of (s, u, z) that looks out.
"""

import math

from facade import blocks
from facade.lines import Line

from . import shapes


def parts(p):
    out = []
    for s, u, turn in p["tables"]:
        out += _table((s, u), turn, p)
    return [("_tables_UNVERIFIED", out, [])]


def _table(at, turn, p):
    """A round table on a foot with four round seats, and a parasol of eight gores."""
    g, t, c = p["ground"], p["table"], p["parasol"]
    out = []
    for r, z0, z1 in (
        (t["foot"], 0.0, 0.03),
        (0.05, 0.02, t["high"] - 0.03),
        (t["radius"], t["high"] - 0.04, t["high"]),
    ):
        skin, lids = blocks.turned(at, [(r, g + z0), (r, g + z1)], 16)
        out += [("round table", skin), ("table", lids)]
    for k in range(4):
        v = math.radians(turn + 90 * k)
        way = Line(at, turn + 90 * k)
        out.append(
            ("table", shapes.box(way, (0.03, t["seat_at"]), (g + 0.2, g + 0.25), (-0.025, 0.025)))
        )
        seat = (at[0] + t["seat_at"] * math.cos(v), at[1] + t["seat_at"] * math.sin(v))
        for r, z0, z1 in (
            (0.03, 0.18, t["seat"] - 0.02),
            (t["seat_radius"], t["seat"] - 0.03, t["seat"]),
        ):
            skin, lids = blocks.turned(seat, [(r, g + z0), (r, g + z1)], 12)
            out += [("round table", skin), ("table", lids)]
    skin, lids = blocks.turned(at, [(0.022, g + t["high"] - 0.02), (0.022, g + c["top"] - 0.05)], 8)
    return [*out, ("round table", skin), ("table", lids), ("canvas", _parasol(at, turn, g, c))]


def _parasol(at, turn, g, c):
    ring = [math.radians(turn + 45 * k + 22.5) for k in range(8)]
    rim = [(at[0] + c["radius"] * math.cos(v), at[1] + c["radius"] * math.sin(v)) for v in ring]
    low, mid, top = g + c["rim"], g + c["rim"] + c["flap"], g + c["top"]
    a, b = [(*v, low) for v in rim], [(*v, mid) for v in rim]
    tip, under = (*at, top), (*at, top - 0.03 - c["flap"])
    out = []
    for i in range(8):
        j = (i + 1) % 8
        out += [[a[i], a[j], b[j], b[i]], [b[i], b[j], tip], [a[j], a[i], under]]
    return out
