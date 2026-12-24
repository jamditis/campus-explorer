"""The Student Center's low wings: deep white bands round flat roofs, grooved walls and ribbons of
glass a metre behind them, a base band and the dark glazing of the lowest floor. Pure; `parts` as in
panzercenter/front.py, the numbers are in wings.json."""

from facade import blocks
from facade.lines import Line
from facade.mass import Mass
from facade.words import word

from .letters import SHAPES
from .shapes import EAST, NORTH, SIDES, SOUTH, WEST, glazed, panelled, places, ribs


def _inside(ends, d):
    return [ends[0] + d, ends[1] - d]


def _walls(p, k):
    """The storey under the roof band of one wing: (known faces, faces of the guessed ribbon)."""
    b, w, g = p["bars"][k], p["walls"], p["walls"]["ribs"]
    s, u = _inside(b["s"], w["back"]), _inside(b["u"], w["back"])
    m, guess = Mass(s, u, w["z"]), []
    open_ = [r for r in p["ribbons"] if r["bar"] == k]
    for side in SIDES:
        across = side in (SOUTH, NORTH)
        ends = s if across else u
        gaps = [r["u"] for r in open_] if side == EAST else []
        if side == EAST and p["door"]["bar"] == k:
            gaps.append(p["door"]["u"])
        lo = ends[0]
        for a, c in [*sorted(gaps), (ends[1], None)]:
            if a - lo > 0.4:
                ribs(m, side, (lo, a), w["rib_z"], g, ends[0])
            lo = c
        for r in open_:
            if side == EAST:
                m.patch(side, r["u"], w["frame_z"], 0.04, "frame")
                half = w["g"]["bar"] / 2
                stops = [r["u"][0], *places(r["u"], r["post"], r["pitch"], 0.3), r["u"][1]]
                for x, y in zip(stops, stops[1:], strict=False):
                    pane = (x + half, y - half)
                    m.patch(side, pane, w["pane"], 0.04 + w["g"]["deep"], "glass")
    if p["door"]["bar"] == k:
        d = p["door"]
        m.patch(EAST, d["u"], (d["z"][0], d["z"][1]), 0.12, "frame")
        (a, c), mid = d["u"], sum(d["u"]) / 2
        for x, y in ((a + 0.16, mid - 0.1), (mid + 0.1, c - 0.16)):
            m.patch(EAST, (x, y), (d["z"][0] + 0.25, d["z"][1] - 0.18), 0.16, "glass")
    for r in p["guess"]:
        if r["bar"] == k:
            t = 0.07
            q = Mass((s[0] - t, s[0] + 0.2), r["u"], w["frame_z"])
            posts = places(r["u"], sum(r["u"]) / 2, p["pitch"], 0.3)
            ends = _inside(r["u"], w["g"]["bar"])
            glazed(q, WEST, ends, w["pane"], posts, [], w["g"] | {"deep": 0.04})
            guess += q.faces("frame", "frame").items()
    return list(m.faces("white", "white").items()), guess


def _foot(p, k):
    """The base band and the lowest floor of the two south wings."""
    b, n, f = p["bars"][k], p["base"], p["foot"]
    u = [b["u"][0], p["north_from"] + 0.1]
    mid = [p["middle"][0], p["middle"][1]]
    band = panelled(b["s"], u, n["z"], n["g"] | {"level": [n["joint"]]}, mid, SIDES, "white",
                    "white")  # fmt: skip
    s, v = _inside(b["s"], f["back"]), [u[0] + f["back"], u[1] - 0.1]
    m = Mass(s, v, (f["z"], n["z"][0] + 0.05))
    ends = _inside(s, f["pier"])
    m.patch(SOUTH, ends, (f["pane"][0] - 0.08, f["pane"][1] + 0.1), 0.05, "frame")
    count, g = round((ends[1] - ends[0]) / f["pitch"]), f["g"]
    for i in range(count):
        x, y = (ends[0] + (ends[1] - ends[0]) * (i + j) / count for j in (0, 1))
        pane = (x + g["bar"] / 2, y - g["bar"] / 2)
        m.patch(SOUTH, pane, f["pane"], 0.05 + g["deep"], "glass")
    return [*band, *m.faces("white", "white").items()]


def _link(p, n):
    """A link between a pylon and a wing: a low band over dark glazing."""
    k, g, t = p["links"], p["walls"]["g"], p["fascia"]["g"]
    top = panelled(n["s"], n["u"], k["z"], t | {"level": []}, p["middle"], (SOUTH,), "white",
                   "roof", k["rim"], k["deck"])  # fmt: skip
    s, u = [n["s"][0] + 0.1, n["s"][1] - 0.1], [n["u"][0] + k["back"], n["u"][1] - 0.02]
    m = Mass(s, u, (k["foot"], k["z"][0] + 0.03))
    posts = places(s, sum(s) / 2, k["pitch"], 0.3)
    glazed(m, SOUTH, _inside(s, 0.1), k["pane"], posts, [], g)
    return [*top, *m.faces("frame", "frame").items()]


def _north(p):
    """The strip along the upper block's north side and the hall before it."""
    n, f = p["north"], p["fascia"]
    t, h, g = n["strip"], n["hall"], f["g"]
    out = panelled(t["s"], t["u"], t["z"], g | {"level": []}, p["middle"], (NORTH,), "white",
                   "roof", t["rim"], t["deck"])  # fmt: skip
    out += panelled(h["s"], h["u"], f["z"], g | {"level": [f["joint"]]}, p["middle"], SIDES,
                    "white", "roof", f["rim"], f["deck"])  # fmt: skip
    return out


def _north_door(d):
    """A plain pair of glass doors in a frame at the landing by the ramp."""
    m = Mass(d["s"], d["u"], d["z"])
    mid, e = sum(d["s"]) / 2, d["stile"]
    for a, b in ((d["s"][0] + 0.06, mid - 0.01), (mid + 0.01, d["s"][1] - 0.06)):
        m.patch(NORTH, (a, b), (d["z"][0] + 0.02, d["head"]), 0.04, "bronze")
        m.patch(NORTH, (a + e, b - e), (d["z"][0] + 0.25, d["head"] - e), 0.06, "glass")
    m.patch(NORTH, _inside(d["s"], 0.06), (d["head"] + 0.06, d["z"][1] - 0.06), 0.04, "glass")
    rods = [("silver", 0.012, (s, d["u"][1] + 0.03, d["z"][0] + 0.9),
             (s, d["u"][1] + 0.03, d["z"][0] + 1.25)) for s in (mid - 0.1, mid + 0.1)]  # fmt: skip
    return list(m.faces("frame", "frame").items()), rods


def _dock(d):
    """The loading dock before the hall: its platform and the lip over its doors, light on top."""
    (s0, s1), (u0, u1), (z0, z1) = (d["lip"][k] for k in "suz")
    return [
        ("frame", blocks.box((s0, s1), (u0, u1), (z0, z1))),
        ("roof", blocks.box((s0 + 0.05, s1 - 0.05), (u0, u1 - 0.05), (z1 - 0.02, z1 + 0.02))),
        ("stair", blocks.box(*(d["platform"][k] for k in "suz"))),
    ]


def parts(p):
    f, known, guess, bands = p["fascia"], [], [], []
    for k, b in enumerate(p["bars"]):
        g = f["g"] | {"level": [f["joint"]]}
        bands += panelled(b["s"], b["u"], f["z"], g, p["middle"], SIDES, "white", "roof",
                          f["rim"], f["deck"])  # fmt: skip
        walls, more = _walls(p, k)
        known += [*walls, *_foot(p, k)]
        guess += more
    links = [face for n in p["links"]["south"] for face in _link(p, n)]
    back = p["walls"]["back"]
    b0, b1 = p["bars"]
    h, z, u0 = p["north"]["hall"], p["north_foot"], p["north_from"]
    low = []  # the plain walls of the north side down to the ground
    for s, u in (
        (_inside(b0["s"], 0.035), (u0, b0["u"][1] - 0.02)),
        (_inside(b1["s"], 0.035), (u0, b1["u"][1] - 0.02)),
    ):
        low += blocks.box(s, u, (z, p["base"]["z"][1] - 0.02))
    low += blocks.box(_inside(h["s"], 0.03), (h["u"][0], h["u"][1] - 0.03), (z, f["z"][0] + 0.02))
    t = p["north"]["strip"]
    low += blocks.box((t["s"][0], t["s"][1]), (t["u"][0], t["u"][1] - back), (z, t["z"][0] + 0.02))
    n = p["shop"]
    line = Line((n["s"], 0.0), 90)
    name = [f for w in n["words"]
            for f in word(SHAPES, line, w["u"], w["z"], n["off"], w["text"], n["gap"])]  # fmt: skip
    return [
        ("_bookstore_name", [("letter_dark", name)], []),
        ("_roof_bands", bands, []),
        ("_walls", known, []),
        ("_links", links, []),
        ("_west_ribbon_UNVERIFIED", guess, []),
        ("_north_roofs", _north(p), []),
        ("_north_walls_UNVERIFIED", [("white", low)], []),
        ("_north_door_UNVERIFIED", *_north_door(p["north"]["door"])),
        ("_loading_dock", _dock(p["dock"]), []),
    ]
