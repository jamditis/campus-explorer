"""The old hall's tiled roofs with what hangs on their eaves: the hipped main roof, the cross roof
behind the gable, the bay's little roof and the connector to the stair tower.

Pure: `parts` gives [(label, [(material key, faces), ...], rods), ...]; faces are rings of (s, u, z)
in the building's frame that look out, rods are thin round bars (material key, radius, foot, head).
The numbers are in roofs.json and hall.json.
"""

import json
from pathlib import Path

from facade import blocks, lowroof, relief
from facade.carved import Side
from facade.masonry import block
from facade.plates import bar
from facade.relief import Patch
from russhall.slopes import clay, slab, tile_ends

from . import dormers

HALL = json.loads(Path(__file__).with_name("hall.json").read_text())["buildings"][0]


def ring(s, u):
    """The outline of a block, anticlockwise from its south-east corner."""
    return [(s[0], u[0]), (s[1], u[0]), (s[1], u[1]), (s[0], u[1])]


def _main_tops(m):
    """The four slopes of the hipped roof, with notches where the gable and the towers stand."""
    (s0, s1), (u0, u1), z = m["eave"]["s"], m["eave"]["u"], m["eave"]["z"]
    r, g, t = m["ridge"], m["gable"], m["towers"]
    low, high = ((s, r["u"], r["z"]) for s in r["s"])
    east, west = [(s0, u0, z)], [(s1, u1, z)]

    def notch(row, places, edge, back):
        lift = z + m["slope"] * abs(back - edge)
        a, b = places
        row += [(a, edge, z), (a, back, lift), (b, back, lift), (b, edge, z)]

    notch(east, g["s"], u0, g["back"])
    for places in reversed(t["s"]):
        notch(west, places[::-1], u1, t["back"])
    return [
        [*east, (s1, u0, z), high, low],
        [(s1, u0, z), (s1, u1, z), high],
        [*west, (s0, u1, z), low, high],
        [(s0, u1, z), (s0, u0, z), low],
    ]


def _caps(way, r):
    c = r["cap"]
    return lowroof.ridge(way, c["length"], c["radius"], c["high"], parts=4)


def _free(m):
    """Whether a place on the main eave is not cut by the gable or a tower."""
    taken = [(0, *m["gable"]["s"]), *((1, *p) for p in m["towers"]["s"])]
    middle = sum(m["eave"]["u"]) / 2
    return lambda s, u: not any((u > middle) == side and a < s < b for side, a, b in taken)


def _eave_tiles(corners, z, slopes, r, keep=None):
    out = []
    for k, slope in enumerate(slopes):
        line, long = blocks.side(corners, k)
        out += tile_ends(line, 0.0, long, z, slope, r["tile"], keep)
    return out


def main_roof(r):
    m, e = r["main"], r["main"]["eave"]
    tops = _main_tops(m)
    sides, under = lowroof.body(tops, m["soffit"])
    corners, ridge = ring(e["s"], e["u"]), m["ridge"]
    low, high = ((s, ridge["u"], ridge["z"]) for s in ridge["s"])
    caps = _caps([low, high], r)
    for (s, u), top in zip(corners, (low, high, high, low), strict=True):
        caps += _caps([(s, u, e["z"]), top], r)
    knobs = []
    for s, u, z in (low, high):
        skin, lids = blocks.turned(
            (s, u), [(0.12, z - 0.05), (0.12, z + 0.1), (0.05, z + 0.17)], 10
        )
        knobs += skin + lids
    ends = _eave_tiles(corners, e["z"], [m["slope"]] * 4, r, _free(m))
    return [
        ("tile", tops), ("shade", sides), ("soffit", under), *clay(ends), *clay(caps, "tile"),
        ("tile", knobs),
    ]  # fmt: skip


def cross_roof(r):
    """The saddle roof from the gable's back into the main roof, with metal in its valleys. Its
    slopes end just past the gable, where a short dark side stands on the main roof; farther back
    they meet that roof."""
    c, m = r["cross"], r["main"]
    (u0, u1), top, at, tops, metal = c["ridge"]["u"], c["ridge"]["z"], c["ridge"]["s"], [], []
    for s in c["ends"]:
        z = top - c["slope"] * abs(s - at)
        meet = m["eave"]["u"][0] + (z - m["eave"]["z"]) / m["slope"]
        face = [(s, u0, z), (at, u0, top), (at, u1, top), (s, meet, z)]
        tops.append(face if s < at else face[::-1])
        metal += bar([(s, meet, z + 0.04), (at, u1 - 0.1, top - 0.02)], 0.2, 0.09)
    sides, under = lowroof.body(tops, c["foot"])
    caps = _caps([(at, u0 + 0.05, top), (at, u1 - 0.1, top)], r)
    return [("tile", tops), ("gutter", [*sides, *under, *metal]), *clay(caps, "tile")]


def bay_roof(r):
    b, e, g = r["bay"], r["bay"]["eave"], r["bay"]["ridge"]
    corners, z = ring(e["s"], e["u"]), e["z"]
    a, b0, c, d = ((*p, z) for p in corners)
    low, high = ((g["s"], u, g["z"]) for u in g["u"])
    tops = [[a, b0, low], [b0, c, high, low], [c, d, high], [d, a, low, high]]
    sides, under = lowroof.body(tops, b["soffit"])
    run = (g["u"][0] - e["u"][0], e["s"][1] - g["s"], e["u"][1] - g["u"][1], g["s"] - e["s"][0])
    caps = _caps([low, high], r)
    for corner, top in ((a, low), (b0, low), (c, high), (d, high)):
        caps += _caps([corner, top], r)
    return [
        ("tile", tops), ("shade", sides), ("soffit", under),
        *clay(_eave_tiles(corners, z, [(g["z"] - z) / x for x in run], r)), *clay(caps, "tile"),
        ("gutter", blocks.loop(corners, [(o, z + h) for o, h in r["small_gutter"]])),
    ]  # fmt: skip


def connector(r):
    """The narrow block between the hall's south hip and the stair tower."""
    c, g, w = r["connector"], r["connector"]["ridge"], r["connector"]["walls"]
    outline, z, skins = ring(w["s"], w["u"]), (w["foot"], w["top"]), {}
    for k, name in ((0, "east"), (2, "west")):
        (line, long), o = blocks.side(outline, k), c["windows"][name]
        a = sorted(line.reach((s, w["u"][0 if k == 0 else 1]))[0] for s in o["s"])
        patches = [Patch(*a, *o["z"], 0.08, "frame")]
        inner = a[0] + 0.07, a[1] - 0.07, o["z"][0] + 0.07, o["z"][1] - 0.07
        patches.append(Patch(*inner, 0.12, "glass"))
        skins[k] = relief.skin(line, (0.0, long), z, patches, (True, True))
    body = blocks.shell(outline, *z, skins)
    walls = [("roofing" if key == "dark" else key, faces) for key, faces in body.items()]
    (u0, u1), e, (s0, s1), far = c["eaves_u"], c["eave"], g["s"], c["eave_end"]
    up = [(s0, g["u"], g["z"]), (s1, g["u"], g["z"])]
    tops = [
        [(s0, u0, e), (far, u0, e), up[1], up[0]],
        [(far, u1, e), (s0, u1, e), up[0], up[1]],
    ]
    under, edges = slab(tops, c["thick"])
    ends, spouts = [], []
    for u, run in ((u0, [(s0 + 0.02, u0), (far, u0)]), (u1, [(far, u1), (s0 + 0.02, u1)])):
        line, long = blocks.side(run, 0)
        ends += tile_ends(line, 0.0, long, e, (g["z"] - e) / abs(g["u"] - u), r["tile"])
        spouts += blocks.strip(run, [(o, e + h) for o, h in r["small_gutter"]])
    roof = [
        ("tile", tops), ("soffit", [*under, *edges]), *clay(ends), *clay(_caps(up, r), "tile"),
        ("gutter", spouts),
    ]  # fmt: skip
    return walls, roof


def _brackets(r, h):
    """The arms under the eave, one on each side of a window of the upper row: (those that
    photographs show, those of the south side)."""
    b, w, out = r["brackets"], h["walls"], ([], [])
    e = b["beside_the_window"]
    east = [*h["axes"]["east"]["south_half"], *h["axes"]["east"]["north_half"]]
    rows = [
        (w["u"][0], 0, [*b["by_the_gable"], *_beside(east, e)]),
        (w["s"][1], 90, _beside(h["axes"]["north"], e)),
        (w["u"][1], 180, _beside(h["axes"]["west"], e)),
        (w["s"][0], 270, [2.0 + b["south"] * k for k in range(3)] + [11.0, 12.2]),
    ]
    taken = [(a - 0.15, z + 0.15) for a, z in r["main"]["towers"]["s"]]
    for face, heading, places in rows:
        side = Side(face, heading)
        for at in places:
            if heading == 180 and any(a < at < z for a, z in taken):
                continue
            arm = lowroof.bracket(side.line, side.sign * at, b["wide"], b["profile"])
            out[heading == 270].extend(arm)
    return out


def _beside(windows, e):
    return [x for a, b in windows for x in (a - e, b + e)]


def _gutters(r):
    """The main eave's gutter, which ends just in front of the gable's corners and at the towers."""
    m, z = r["main"], r["main"]["eave"]["z"]
    ((s0, s1), (u0, u1)), (g0, g1) = (m["eave"][k] for k in "su"), m["gable"]["s"]
    (a0, a1), (b0, b1) = m["towers"]["s"]
    runs = [
        [(g1 - 0.05, u0), (s1, u0), (s1, u1), (b1 - 0.02, u1)],
        [(b0 + 0.02, u1), (a1 - 0.02, u1)],
        [(a0 + 0.02, u1), (s0, u1), (s0, u0), (g0 + 0.05, u0)],
    ]
    profile = [(o, z + h) for o, h in r["gutter"]]
    return [f for run in runs for f in blocks.strip(run, profile)]


def _downspouts(r, h):
    d, out, straps = r["downspouts"], [], []
    e, wide = r["main"]["eave"], d["wide"]
    for name, k, way in (("east", 0, 1), ("west", 1, -1)):
        edge, wall, side = e["u"][k], h["walls"]["u"][k], Side(h["walls"]["u"][k], 180 * k)
        for p in d[name]:
            near, far = edge + way * 0.02, wall - way * (wide / 2 + 0.06)
            run = [
                (p["gutter"], near, 136.62),
                (p["gutter"], near, 136.42),
                (p["wall"], far, 136.1),
            ]
            run.append((p["wall"], far, p["foot"]))
            out += lowroof.square_pipe(run, wide, (1.0, 0.0))
            a = side.sign * p["wall"]
            for z in d["straps"]:
                if z > p["foot"] + 0.3:
                    straps += block(
                        side.line, (a - 0.09, a + 0.09), (-wide - 0.08, 0.01), (z, z + 0.04)
                    )
    return out + straps


def _on_the_roof(r):
    """Vent pipes with their white sheets, and the lightning rods on the ridge."""
    m, pipes, sheets = r["main"], [], []
    for s, u in r["vent_pipes"]:
        z = m["eave"]["z"] + m["slope"] * (m["eave"]["u"][1] - u)
        skin, lids = blocks.turned((s, u), [(0.06, z - 0.1), (0.06, z + 0.5)], 10)
        pipes += skin + lids
        half, rise = 0.17, m["slope"] * 0.17
        sheets += bar(
            [(s, u - half, z + rise + 0.045), (s, u + half, z - rise + 0.045)], 2 * half, 0.06
        )
    ridge, rods = m["ridge"], r["rods"]
    foot, head = ridge["z"], ridge["z"] + rods["high"]
    thin = [("iron", 0.009, (s, ridge["u"], foot), (s, ridge["u"], head)) for s in rods["s"]]
    return [("gutter", pipes), ("flashing", sheets)], thin


def parts(r, h=HALL):
    walls, roof = connector(r)
    things, rods = _on_the_roof(r)
    arms, south_arms = _brackets(r, h)
    outline = ring(h["walls"]["s"], h["walls"]["u"])
    return [
        ("_main", main_roof(r), []),
        ("_cross", cross_roof(r), []),
        ("_bay", bay_roof(r), []),
        ("_connector_walls_UNVERIFIED", walls, []),
        ("_connector", roof, []),
        ("_dormers", dormers.made(r), []),
        ("_eave", [("soffit", arms + blocks.loop(outline, r["frieze"]))], []),
        ("_south_brackets_UNVERIFIED", [("soffit", south_arms)], []),
        ("_gutters", [("gutter", _gutters(r)), ("spout", _downspouts(r, h))], []),
        ("_vents_and_rods", things, rods),
    ]
