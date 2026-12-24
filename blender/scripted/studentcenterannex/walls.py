"""The Annex's walls: light precast panels with a grid of joints under a thin metal coping, the
ribbon window to the terrace, two doors and their signs, and a low roof inside a parapet. Pure;
`parts` as in panzercenter/front.py. In walls.json a place on a wall is (b, a): b runs to the east
and a to the north, square to the long front."""

from facade import blocks, relief
from facade.relief import Patch
from facade.words import word
from studentcenter.letters import SHAPES


def _grid(a, z, n, clear=()):
    """The joints of a wall `a` long: upright ones every panel and level ones, but not in `clear`,
    a list of (a0, a1, z0, z1)."""
    half, out = n["wide"] / 2, []

    def spans(lo, hi, holes):
        for h0, h1 in sorted(holes):
            if h0 - lo > 0.05:
                yield lo, h0
            lo = max(lo, h1)
        if hi - lo > 0.05:
            yield lo, hi

    for h in n["level"]:
        holes = [(c[0] - 0.02, c[1] + 0.02) for c in clear if c[2] - 0.03 < h < c[3] + 0.03]
        for x0, x1 in spans(0.02, a - 0.02, holes):
            out.append(Patch(x0, x1, h - half, h + half, n["deep"], "joint"))
    count = int((a - 0.3 - n["first"]) // n["pitch"]) + 1
    for x in (n["first"] + i * n["pitch"] for i in range(count)):
        holes = [(c[2] - 0.02, c[3] + 0.02) for c in clear if c[0] - 0.03 < x < c[1] + 0.03]
        for z0, z1 in spans(z[0], z[1], holes):
            out.append(Patch(x - half, x + half, z0, z1, n["deep"], "joint"))
    return out


def _window(w, g):
    """A ribbon of panes behind white posts."""
    (a0, a1), (z0, z1), b = w["a"], w["z"], g["post"]
    edges = [a0 - b / 2, *w["posts"], a1 + b / 2]
    out = [Patch(a0 - 0.05, a1 + 0.05, z0 - 0.05, z1 + 0.05, g["back"], "white")]
    for x, y in zip(edges, edges[1:], strict=False):
        out.append(Patch(x + b / 2, y - b / 2, z0, z1, g["back"] + g["deep"], "glass"))
    return out


def _door(d, g):
    """A pair of leaves under a dark transom: (patches, the bows to pull as rods along the wall)."""
    (a0, a1), (z0, z1), (t0, t1) = d["a"], d["z"], d["transom"]
    mid, s = (a0 + a1) / 2, d["stile"]
    out = [
        Patch(a0 - 0.04, a1 + 0.04, z0 - 0.02, t1 + 0.04, g["back"], d["frame"]),
        Patch(a0 + 0.03, a1 - 0.03, t0, t1, g["back"] + g["deep"], "glass"),
    ]
    for x, y in ((a0, mid - 0.01), (mid + 0.01, a1)):
        out.append(Patch(x, y, z0, z1, g["back"] + 0.02, d["leaf"]))
        for lo, hi in d["panes"]:
            if d["rim"]:
                rim = x + s - 0.04, y - s + 0.04, lo - 0.04, hi + 0.04
                out.append(Patch(*rim, g["back"] + 0.005, "white"))
            out.append(Patch(x + s, y - s, lo, hi, g["back"] + 0.04, "glass"))
    pulls = [(mid + k * 0.09, g["back"] - 0.05, z0 + h) for k in (-1, 1) for h in (0.85, 1.2)]
    return out, pulls


def _skins(p, ring, sides):
    """{side of the ring: the skin with its patches}, and the rods of the doors."""
    skins, rods, g, z = {}, [], p["frames"], (p["foot"], p["top"])
    for k, n in sides.items():
        line, long = blocks.side(ring, int(k))
        patches, clear = [], []
        for w in n.get("windows", ()):
            patches += _window(w, g)
            clear.append((*w["a"], *w["z"]))
        for d in n.get("doors", ()):
            made, pulls = _door(d, g)
            patches += made
            clear.append((*d["a"], d["z"][0], d["transom"][1]))
            for low, high in zip(pulls[::2], pulls[1::2], strict=True):
                u, v = ((*line.at(q[0], q[1]), q[2]) for q in (low, high))
                rods.append(("silver", 0.012, u, v))
        if "block" in n:
            patches.insert(0, Patch(*n["block"]["a"], *n["block"]["z"], 0.0, "block"))
        if "courses" in n:  # the painted blocks under the window
            c, half = n["courses"], p["joints"]["wide"] / 2
            h = c["z"][0]
            while h < c["z"][1]:
                patches.append(Patch(*c["a"], h - half, h + half, p["joints"]["deep"], "joint"))
                h += c["pitch"]
        grid = p["joints"] | {"level": n.get("level", p["joints"]["level"]), "first": n["first"]}
        grid["pitch"] = n.get("pitch", grid["pitch"])
        if n.get("panels", True):
            patches += _grid(long, (n.get("from", p["ground"]), p["top"] - 0.12), grid, clear)
        skins[int(k)] = relief.skin(line, (0.0, long), z, patches)
    return skins, rods


def _block(p, n):
    """One half of the building as a closed shell round its roof."""
    skins, rods = _skins(p, n["ring"], n["sides"])
    inset = [p["parapet"] if k not in n["inner"] else 0 for k in range(len(n["ring"]))]
    faces = blocks.shell(n["ring"], p["foot"], p["top"], skins, inset, p["deck"])
    names = {"wall": "panel", "round wall": "panel", "dark": "roof"}
    return list(relief.merged(*({names.get(k, k): f} for k, f in faces.items())).items()), rods


def _signs(p, ring):
    """The signs at the doors, the small plate and the lamp on the slanting wall."""
    made = {"sign": [], "plate": [], "ochre": [], "lamp_lens": [], "sign_white": []}
    for n in p["signs"]:
        line, _ = blocks.side(ring, n["side"])
        (a0, a1), (z0, z1), d = n["a"], n["z"], n["deep"]
        foot = [line.at(a, v) for a, v in ((a0, -d), (a1, -d), (a1, 0.02), (a0, 0.02))]
        made[n["what"]] += _upright(foot, z0, z1)
        for w in n.get("words", ()):
            made["sign_white"] += word(SHAPES, line, w["a"], w["z"], (d - 0.004, d + 0.014),
                                       w["text"], 0.3)  # fmt: skip
        if n["what"] == "ochre":
            foot = [line.at(a, v) for a, v in ((a0 + 0.03, -d + 0.03), (a1 - 0.03, -d + 0.03),
                                              (a1 - 0.03, -0.03), (a0 + 0.03, -0.03))]  # fmt: skip
            made["lamp_lens"] += _upright(foot, z0 - 0.012, z0 + 0.02)
    return [(k, f) for k, f in made.items() if f]


def _upright(foot, z0, z1):
    return [*blocks.shell(foot, z0, z1)["wall"], [(*q, z1) for q in foot]]


def _vent(v, deck):
    skin, ends = blocks.turned(v["at"], [(r, deck + h) for r, h in v["profile"]], 12)
    return [*skin, *ends]


def _roof_things(p):
    made = {"coping": [], "upturn": [], "white": []}
    made["coping"] += blocks.loop(p["outline"], p["coping"])
    for b in p["stubs"]:
        made["upturn"] += blocks.box(b["s"], b["u"], (p["deck"] - 0.05, b["top"]))
        made["coping"] += blocks.box((b["s"][0] - 0.02, b["s"][1] + 0.02),
                                     (b["u"][0] - 0.02, b["u"][1] + 0.02),
                                     (b["top"] - 0.03, b["top"] + 0.05))  # fmt: skip
    for v in p["vents"]:
        made["white"] += _vent(v, p["deck"])
    return list(made.items())


def parts(p):
    east, rods = _block(p, p["east"])
    west, _ = _block(p, p["west"])
    return [
        ("", east, rods),
        ("_west_and_south_UNVERIFIED", west, []),
        ("_signs", _signs(p, p["east"]["ring"]), []),
        ("_roof", _roof_things(p), []),
    ]
