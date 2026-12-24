"""The Student Center's long upper block: two bands of white precast panels round dark ribbons of
glass, the recess of the south front and the lower storey between the wings. Pure; `parts` as in
panzercenter/front.py, the numbers are in main.json."""

from facade import blocks
from facade.mass import Mass, extruded

from .shapes import EAST, NORTH, SIDES, SOUTH, WEST, glazed, mirrored, panelled


def _ribbon(p):
    """The upper ribbon: panes between dark posts, broad ones beside the windows that open."""
    w, (ms, mu) = p["ribbon"], p["middle"]
    m = Mass(w["s"], w["u"], w["z"])
    for side in (SOUTH, NORTH):
        for run in w["runs"]:
            for way in (-1, 1) if run["both"] else (1,):
                ends = [ms + way * v for v in run["ends"]]
                posts = [(ms + way * v, b) for v, b in run["posts"]]
                glazed(m, side, ends, w["panes"], posts, w["rails"], w["g"])
    for side in (EAST, WEST):
        ends = [w["u"][0] + w["corner"], w["u"][1] - w["corner"]]
        posts = [mu + k * w["end_pitch"] for k in range(-9, 10)]
        glazed(m, side, ends, w["panes"], posts, w["rails"], w["g"])
    return m.faces("frame", "frame").items()


def _lower(p):
    """The lower storey between the two bands of the wings' roofs, with its low ribbons and the tall
    glazing of the recess."""
    w, c, r, g, ms = p["lower"], p["court"], p["low_ribbon"], p["ribbon"]["g"], p["middle"][0]
    m = Mass(w["s"], w["u"], w["z"])
    for side in (SOUTH, NORTH):
        for run in r["runs"]:
            if (side == SOUTH and "north" in run) or (side == NORTH and "south" in run):
                continue  # what only the other front has
            for way in run["ways"]:
                ends = [ms + way * v for v in run["ends"]]
                m.patch(side, ends, run["z"], 0.03, "frame")
                inner = [min(ends) + 0.07, max(ends) - 0.07]
                z = [run["z"][0] + 0.07, run["z"][1] - 0.1]
                posts = [ms + way * v for v in run["posts"]]
                half = g["bar"] / 2
                stops = [inner[0] - half, *sorted(posts), inner[1] + half]
                for a, b in zip(stops, stops[1:], strict=False):
                    m.patch(side, (a + half, b - half), z, 0.03 + g["deep"], "glass")
    ends = (ms - c["half"], ms + c["half"])
    m.patch(SOUTH, ends, c["z"], 0.0, "frame")
    d, (b0, b1), t = g["deep"], c["beam"], c["transom"]
    e = c["edge"]
    for way in (-1, 1):
        stops = [0.0, *c["main"], c["half"] - e + c["post"] / 2]
        for k, (a, b) in enumerate(zip(stops, stops[1:], strict=False)):
            lo, hi = a + c["post"] / 2, b - c["post"] / 2
            cuts = [(lo, hi)]
            if k:  # the two outer bays have a thin post and a thin rail more
                x, h = (a + b) / 2, c["thin"] / 2
                cuts = [(lo, x - h), (x + h, hi)]
            for x0, x1 in cuts:
                a01 = (ms + way * x0, ms + way * x1)
                if k:
                    m.patch(SOUTH, a01, (b1, t - c["thin"] / 2), d, "glass")
                    m.patch(SOUTH, a01, (t + c["thin"] / 2, c["z"][1] - e), d, "glass")
                else:
                    m.patch(SOUTH, a01, (b1, c["z"][1] - e), d, "glass")
            if k:
                m.patch(SOUTH, (ms + way * lo, ms + way * hi), (c["z"][0] + e, b0), d, "glass")
    porch = c["main"][0] - c["post"] / 2
    m.patch(SOUTH, (ms - porch, ms + porch), (c["z"][0] + 0.02, b0), c["porch"], "frame")
    m.patch(SOUTH, ends, (b0, b1), -0.02, "bronze")
    return m.faces("white", "white").items()


def _sills(p):
    """The sloping white upstands between the wings' roofs and the low ribbons on the south side."""
    out = []
    for s in p["sills"]["s"]:
        sides, ends = extruded(p["sills"]["section"], s)
        out += [*sides, *ends]
    for s in p["sills"]["links"]:
        out += blocks.box(s, p["sills"]["link_u"], p["sills"]["link_z"])
    return [("white", out)]


def _knobs(p):
    """The small white blocks on the ledge under the upper ribbon."""
    k, ms, out = p["knobs"], p["middle"][0], []
    for i in range(k["count"]):
        for way in (-1, 1):
            s = ms + way * (k["first"] + i * k["pitch"])
            out += blocks.box((s - k["wide"] / 2, s + k["wide"] / 2), k["u"], k["z"])
    return [("white", out)]


def parts(p):
    f, g, mid, mu = p["bands"], p["bands"]["g"], p["middle"], p["middle"][1]
    upper = panelled(f["s"], f["u"], f["upper"], g | {"level": [f["upper_joint"]]}, mid, SIDES,
                     "white", "roof", f["rim"], f["deck"], f["hidden"])  # fmt: skip
    low = g | {"level": [f["lower_joint"]]}
    cut, b = f["lower_east"], f["box"]
    lower = panelled((f["s"][0], cut), f["u"], f["lower"], low, mid, (SOUTH, NORTH, WEST),
                     "white", "white", hidden=f["hidden"])  # fmt: skip
    rims = [b["rim"], b["rim"], b["rim"], 0]
    over = panelled((cut, b["s"]), f["u"], f["lower"], low, mid, (SOUTH, NORTH, EAST), "white",
                    "dark_roof", rims, b["deck"])  # fmt: skip
    e = p["east_end"]
    end = [("white", blocks.box(e["s"], e["u"], e["z"]))]
    sills, knobs = _sills(p), _knobs(p)
    return [
        ("_upper_band", upper, []),
        ("_lower_band", [*lower, *over, *knobs, *mirrored(knobs, mu)], []),
        ("_upper_ribbon", list(_ribbon(p)), []),
        ("_lower_storey", [*_lower(p), *end, *sills, *mirrored(sills, mu)], []),
    ]
