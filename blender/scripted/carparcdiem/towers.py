"""CarParc Diem's two stair towers: walls with a tall glazed strip under a round arch in a field of
brick-red tile, balconies before it, small square windows, a curved gable, a glazed storey over the
shoulder and a wide hip roof; and the lobby behind the door at the foot, open to the deck.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out. Places along a face are s or u of the deck's own frame.
"""

import math

from facade import balcony, blocks, clip, corners, hiproof, mass, patchwork, strata

from . import structure

GUARD = {"panels": 4, "rail": 0.06, "pitch": 0.2, "slat": 0.085, "thick": 0.022}
BAR = 0.09  # the frames' width
FRAME, PANE, SPANDREL = 0.17, 0.21, 0.09  # how far they lie behind the wall
BEAM = (-0.75, 0.1)  # the middle of a pane that a floor's edge fills lies so far over its level
SHEET = (0.045, 0.057)  # the lantern's panes lie so deep in its frame of bars


class Face:
    """One of a tower's four walls, with its own places."""

    def __init__(self, plan, name, inset=0.0):
        s0, s1 = plan["s"][0] + inset, plan["s"][1] - inset
        u0, u1 = plan["u"][0] + inset, plan["u"][1] - inset
        start, degrees, self.long = {
            "east": ((s0, u0), 0, s1 - s0),
            "north": ((s1, u0), 90, u1 - u0),
            "west": ((s1, u1), 180, s1 - s0),
            "south": ((s0, u1), 270, u1 - u0),
        }[name]
        self.name, self.line = name, corners.Cornered(start, degrees, self.long)
        self.sign = 1 if name in ("east", "north") else -1
        self.zero = start[1] if name in ("north", "south") else start[0]

    def a(self, c):
        return self.sign * (c - self.zero)

    def span(self, places):
        return tuple(sorted(self.a(c) for c in places))


def glazing(ring, mullions, transoms, beams=()):
    """A glazed field with a frame: pieces for patchwork.py. `ring` is its convex outline. Behind
    the panes at the heights `beams` a floor's pale edge shows."""
    a, z = [p[0] for p in ring], [p[1] for p in ring]
    inner, half = _shrunk(ring, BAR), BAR / 2
    xs = [min(a), *sorted(m for m in mullions if min(a) + BAR < m < max(a) - BAR), max(a)]
    ys = [min(z), *sorted(t for t in transoms if min(z) + 0.15 < t < max(z) - 0.15), max(z)]
    panes = []
    for x0, x1 in zip(xs, xs[1:], strict=False):
        for y0, y1 in zip(ys, ys[1:], strict=False):
            pane = clip.between(inner, (x0 + half, x1 - half), (y0 + half, y1 - half))
            if pane and patchwork.area(pane) > 0.01:
                panes.append(pane)
    out = []
    for p in panes:
        z = sum(v for _, v in p) / len(p)
        pale = any(BEAM[0] < z - b < BEAM[1] for b in beams)
        out.append(patchwork.Piece(p, PANE, "beam" if pale else "glass", "maroon"))
    return out + [patchwork.Piece(r, FRAME, "maroon") for r in patchwork.around(ring, panes)]


def _shrunk(ring, by):
    """A convex ring drawn in by `by` on every side."""
    out = ring
    for p, q in zip(ring, [*ring[1:], ring[0]], strict=True):
        long = math.dist(p, q)
        n = (-(q[1] - p[1]) / long, (q[0] - p[0]) / long)
        at = n[0] * p[0] + n[1] * p[1] + by
        out = clip.half(out, lambda v, n=n: n[0] * v[0] + n[1] * v[1], at)
    return out


def strip(f, n, plan):
    """The glazed strip with the tile round it, from the foot of the wall to the arch's crown."""
    axis, levels = f.a(n["axis"]), structure.read()["levels"]
    r, spring = n["outer"], n["crown"] - n["outer"]
    outer = strata.arch((axis - r, axis + r), spring, n["crown"])[1:]
    e = n["inner"]
    inner = strata.arch((axis - e, axis + e), n["foot"], spring + e)
    head = [p for p in inner if p[1] > spring - 1e-6]
    tile = [(axis + e, spring), *outer, *([(axis - r, spring)] if outer[-1][0] > axis - r else [])]
    tile = _once([*tile, *reversed([p for p in head if p != (axis + e, spring)])])
    foot, out = plan["foot"], [patchwork.Piece(tile, -0.02, "tile")]
    for a0, a1 in ((axis - r, axis - e), (axis + e, axis + r)):
        for z0, z1 in ((foot, n["foot"]), (n["foot"], spring)):
            out.append(patchwork.Piece(patchwork.box(a0, a1, z0, z1), -0.02, "tile"))
    sill = 0.0 if "kerb" not in n else -n["kerb"]
    out.append(patchwork.Piece(patchwork.box(axis - e, axis + e, foot, n["foot"]), sill, "wall"))
    mullions = [axis + f.sign * m for m in n["mullions"]]
    transoms = [z + dz for z in levels for dz in (0.17, -0.80, -1.80, -2.15)]
    at, beams = n["foot"], n.get("beams", ())
    if "door" in n:
        d = n["door"]
        for a0, a1 in ((axis - e, axis - d["half"]), (axis + d["half"], axis + e)):
            out += glazing(patchwork.box(a0, a1, at, d["head"]), (), d["rails"])
        at = d["head"]
    for z0, z1 in n["spandrels"]:
        out += glazing(clip.between(inner, z=(at, z0)), mullions, transoms, beams)
        out.append(patchwork.Piece(patchwork.box(axis - e, axis + e, z0, z1), SPANDREL, "tile"))
        at = z1
    return out + glazing(clip.between(inner, z=(at, n["crown"])), mullions, transoms, beams)


def _once(ring):
    return [p for p, q in zip(ring, [ring[-1], *ring[:-1]], strict=True) if math.dist(p, q) > 1e-6]


def window(f, w):
    """A small square window for strata.py: its frame with a bar beside the middle and a rail."""
    a0, a1 = f.span(w["at"])
    ring, bar = patchwork.box(a0, a1, *w["z"]), 0.08
    m = (a0 + a1) / 2 + f.sign * w["bar"]
    rail, panes = w["z"][0] + 0.42, []
    for x in ((a0 + bar, m - 0.03), (m + 0.03, a1 - bar)):
        for y in ((w["z"][0] + bar, rail - 0.03), (rail + 0.03, w["z"][1] - bar)):
            panes.append(patchwork.box(*x, *y))
    fill = [(p, 0.23, "glass") for p in panes]
    fill += [(p, 0.2, "maroon") for p in patchwork.around(ring, panes)]
    return {"ring": ring, "fill": fill, "flat": True, "a": (a0, a1), "z": tuple(w["z"])}


def wall(plan, name):
    """One wall as a closed body: [(material key, faces), ...]."""
    f, n = Face(plan, name), plan["strips"].get(name)
    foot, top, pieces = plan["foot"], plan["shoulder"], []
    opened = [window(f, w) for w in plan["windows"].get(name, ())]
    for w in plan["niches"].get(name, ()):
        ring = patchwork.box(*f.span(w["at"]), *w["z"])
        opened.append(strata.recess(ring, [(*w["z"], 0.2)]))
    strings = [(z, z + 0.03, 0.015, []) for z in plan["joints"]]
    gaps, inside = [], plan["inside_doors"]
    if name == inside["side"]:
        level = plan["lobby"][1]
        gaps.append((*f.span(inside["at"]), level, level + inside["high"]))
    if n:
        axis, r, spring = f.a(n["axis"]), n["outer"], n["crown"] - n["outer"]
        gaps.append((axis - r, axis + r, foot, spring))
        pieces = strip(f, n, plan)
        arc = strata.arch((axis - r, axis + r), spring, n["crown"])[2:]
        k = min(range(len(arc)), key=lambda i: -arc[i][1])
        right = [*reversed([(axis + r, spring), *arc[: k + 1]])]
        left = [*reversed(arc[k:])]
        if math.dist(left[0], (axis - r, spring)) > 1e-6:
            left = [(axis - r, spring), *left]
        crown = [(axis, top)] if top - n["crown"] > 1e-6 else []
        pieces += [
            patchwork.Piece(_once([(0, spring), *left, *crown, (0, top)]), 0.0, "wall"),
            patchwork.Piece(_once([*right, (f.long, spring), (f.long, top), *crown]), 0.0, "wall"),
        ]
        top = spring
    strings = [s for s in strings if s[1] < top - 0.01]
    walls, deck = [(0.0, f.long, foot, top)], plan["deck"]
    if name in deck["spans"]:  # over the roof's deck the glass goes down to the floor
        a0, a1 = f.span(deck["spans"][name])
        walls = [(0.0, a0, foot, top), (a0, a1, foot, deck["floor"]), (a1, f.long, foot, top)]
        walls = [w for w in walls if w[1] - w[0] > 1e-6]
    pieces += strata.layout(walls, opened, strings, (), gaps)
    return list(patchwork.skin(f.line, pieces, plan["thick"], "lobby").items())


def lattice(a, z, posts, rails, bar, d):
    """The straight bars of a glazed field `d` behind the wall's face, posts from the foot to the
    head and rails between them; the panes' places stay open."""
    half, out = bar / 2, []
    xs = [a[0] + half, *(x for x in posts if a[0] + 0.25 < x < a[1] - 0.25), a[1] - half]
    ys = [z[0] + half, *rails, z[1] - half]
    for x in xs:
        out.append(patchwork.Piece(patchwork.box(x - half, x + half, *z), d, "maroon"))
    for x0, x1 in zip(xs, xs[1:], strict=False):
        for y in ys:
            ring = patchwork.box(x0 + half, x1 - half, y - half, y + half)
            out.append(patchwork.Piece(ring, d, "maroon"))
    return out


def lantern(plan):
    """The glazed storey over the shoulder, which goes down to the roof's deck on the deck's side.
    One sees through it: the bars are real and one thin sheet of clear glass goes through them."""
    n, d, out = plan["lantern"], plan["deck"], {"maroon": [], "clear": []}
    top, bar = plan["shoulder"], 0.07
    for name, lites in n["lites"].items():
        f = Face(plan, name, n["inset"])
        posts = [bar / 2 + (f.long - bar) * k / lites for k in range(1, lites)]
        fields = [((0.0, f.long), (top - 0.03, n["top"]), n["rails"][name])]
        if name in d["spans"]:
            a0, a1 = f.span(d["spans"][name])
            ends = max(a0, 0.0), min(a1, f.long)
            fields.append((ends, (d["floor"] - 0.01, top - 0.03), d["rails"]))
        front, back = (
            [p for a, z, rails in fields for p in lattice(a, z, posts, rails, bar, d0)]
            for d0 in (0.0, 0.1)
        )
        # the back is the front once more: patchwork's own is not made for a net of openings
        body = patchwork.skin(f.line, front, 0.1, "open")
        out["maroon"] += body["maroon"]
        out["maroon"] += [r[::-1] for r in patchwork.skin(f.line, back)["maroon"]]
        for (a0, a1), (z0, z1), _ in fields:
            ring = patchwork.box(a0 + 0.02, a1 - 0.02, z0 + 0.02, z1 - 0.02)
            out["clear"] += mass.upright(f.line, ring, SHEET)
    return list(out.items())


def under_the_roof(plan):
    """What one sees through the lantern: the floor at the roof's level, white posts in the corners
    and lamps under the ceiling."""
    (s0, s1), (u0, u1), t = plan["s"], plan["u"], plan["thick"]
    n, floor, top = plan["lantern"], plan["deck"]["floor"], plan["roof"]["soffit"] + 0.02
    room, posts, lamps = ((s0 + t, s1 - t), (u0 + t, u1 - t)), [], []
    for s in (s0 + t + 0.25, s1 - t - 0.25):
        for u in (u0 + t + 0.25, u1 - t - 0.25):
            posts += blocks.box((s - 0.1, s + 0.1), (u - 0.1, u + 0.1), (floor - 0.02, top))
    for part in n["lamps"]:
        s, u = s0 + (s1 - s0) * part, (u0 + u1) / 2
        lamps += blocks.box((s - 0.08, s + 0.08), (u - 0.61, u + 0.61), (top - 0.12, top))
    return [
        ("slab", blocks.box(*room, (floor - 0.2, floor))),
        ("post", posts),
        ("tube", lamps),
    ]


def vents(plan):
    """The small three-cornered vents on the roof's north slope."""
    v, r, out = plan["vents"], plan["roof"], []
    s1, h = r["place"][1], v["half"]

    def z(s):
        return r["z"] + r["fall"] * (s1 - s)

    top = z(v["peak"]) + 0.02
    for u in v["at"]:
        a, b, c = (v["foot"], u - h, z(v["foot"])), (v["foot"], u + h, z(v["foot"])), None
        peak, back = (v["foot"], u, top), (v["peak"], u, top)
        c = [(v["foot"], u - h, a[2] - 0.05), (v["foot"], u + h, b[2] - 0.05)]
        low = (v["peak"], u, top - 0.1)
        out += [[c[0], c[1], peak], [c[0], peak, back], [c[1], back, peak]]
        out += [[c[0], back, low], [c[1], low, back], [c[0], low, c[1]]]
    return out


def gables(plan):
    """The curved gables before the glazed storey."""
    out = []
    for name, n in plan["strips"].items():
        f, g = Face(plan, name), n["gable"]
        a, foot = f.a(g["at"]), plan["shoulder"]
        right = [(a + r, z) for r, z in g["ring"]]
        left = [(a - r, z) for r, z in reversed(g["ring"]) if r]
        edge = [(a - g["ring"][0][0], foot), (a + g["ring"][0][0], foot)]
        out += mass.upright(f.line, [*edge, *right, *left], (0.0, 0.118))
    return out


def balconies(plan):
    out = []
    for name, n in plan["strips"].items():
        f = Face(plan, name)
        for b in n["balconies"]:
            a = f.a(n["axis"])
            out += balcony.guard(f.line, (a - b["half"], a + b["half"]), b["z"], 0.155, GUARD)
    return out


def _round(line, a, z, r, d, parts=16):
    """A flat round body on a wall."""
    turn = [2 * math.pi * k / parts for k in range(parts)]
    return mass.upright(line, [(a + r * math.cos(t), z + r * math.sin(t)) for t in turn], d)


def dome(line, a, z, half, out):
    """A dark round lamp on a wall whose lower half gives light: {material key: faces}."""
    turn = [math.pi * (1 + k / 8) for k in range(9)]
    ring = [(a + 0.8 * half * math.cos(v), z + 0.8 * half * math.sin(v)) for v in turn]
    return {
        "rail": _round(line, a, z, half, (-out, 0.02)),
        "lens": mass.upright(line, ring, (-out - 0.03, -out + 0.02)),
    }


def _flood(line, a, z, half, out):
    """A flood lamp: a plate on the wall, an arm out and up, and a wide flat head."""
    foot, top = z
    faces = corners.strip(
        line,
        a - 0.06,
        a + 0.06,
        [(-0.02, foot), (0.05, foot), (0.05, foot + 0.2), (-0.02, foot + 0.2)],
    )
    arm = [(0.03, foot + 0.08), (out - 0.1, foot + 0.08), (out - 0.1, top - 0.13)]
    arm += [(out - 0.16, top - 0.13), (out - 0.16, foot + 0.14), (0.03, foot + 0.14)]
    faces += corners.strip(line, a - 0.025, a + 0.025, arm)
    head = [(out - 0.3, top - 0.13), (out, top - 0.17), (out + 0.03, top - 0.02), (out - 0.3, top)]
    return faces + corners.strip(line, a - half, a + half, head)


def fittings(plan):
    """Lamps and boxes on the walls: {material key: faces}."""
    keys = {"box": "case", "sign": "sign", "strobe": "strobe"}
    out = {}
    for name, things in plan["fittings"].items():
        f = Face(plan, name)
        for t in things:
            a, z, o, h, made = f.a(t["at"]), t["z"], t["out"], t["half"], {}
            if t["what"] == "dome":
                made = dome(f.line, a, sum(z) / 2, h, o)
            elif t["what"] == "flood":
                made["rail"] = _flood(f.line, a, z, h, o)
            elif t["what"] == "hose":  # the fire brigade's connection
                made["brass"] = _round(f.line, a, sum(z) / 2, h, (-o, 0.02), 12)
            else:
                ring = patchwork.box(a - h, a + h, *z)
                made[keys[t["what"]]] = mass.upright(f.line, ring, (-o, 0.02))
            for key, faces in made.items():
                out.setdefault(key, []).extend(faces)
    return out


def lobby(plan):
    """The floor and the ceiling of the room behind the door, and doors to the other levels."""
    (s0, s1), (u0, u1), t = plan["s"], plan["u"], plan["thick"]
    d, (n, floor) = structure.read(), plan["lobby"]
    room = (s0 + t, s1 - t), (u0 + t, u1 - t)
    out = [
        ("lobby_floor", blocks.box(*room, (floor - 0.25, floor))),
        ("lobby", blocks.box(*room, (floor + 2.75, floor + 3.0))),
    ]
    inside, doors = plan["inside_doors"], []
    f = Face(plan, inside["side"])
    a0, a1 = f.span(inside["at"])
    for k, z in enumerate(d["levels"]):
        if n < k < len(d["levels"]) - 1:
            ring = patchwork.box(a0, a1, z - 0.05, z + inside["high"])
            doors += mass.upright(f.line, ring, (-0.03, 0.02))
    return [*out, ("maroon", doors)]


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    walls, seen = {}, [n for n in ("east", "north", "west", "south")]
    for name in seen:
        for key, faces in wall(plan, name):
            walls.setdefault(key, []).extend(faces)
    return [
        ("_walls", list(walls.items()), []),
        ("_gables", [("wall", gables(plan))], []),
        ("_lantern", lantern(plan), []),
        ("_lantern_inside_UNVERIFIED", under_the_roof(plan), []),
        ("_roof", list(hiproof.roof(plan["roof"]["place"], plan["roof"]).items()), []),
        *([("_vents", [("roof", vents(plan))], [])] if "vents" in plan else []),
        ("_balconies", [("rail", balconies(plan))], []),
        ("_fittings", list(fittings(plan).items()), []),
        ("_lobby_UNVERIFIED", lobby(plan), []),
    ]
