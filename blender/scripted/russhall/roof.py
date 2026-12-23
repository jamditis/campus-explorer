"""Russ Hall's tiled roofs with what hangs on their eaves: the two hipped wings, the centre between
them with its broken north eave, tile ends, caps, copper gutters and downspouts, the boarded
undersides on their brackets. Dormers and what stands on the roof are in modules of their own.

Pure: `parts` gives [(label, [(material key, faces), ...], rods), ...]; faces are rings of (s, u, z)
in the building's frame that look out, rods are thin round bars (material key, radius, foot, head).
The numbers are in roof.json.
"""

import math

from facade import blocks, lowroof
from facade.lines import Line
from facade.plates import bar

from . import dormers, rooftop
from .slopes import clay, slab, tile_ends


class Hall:
    """The roof's measured lines."""

    def __init__(self, r):
        self.r = r
        self.wings = {}
        w = r["wings"]
        for name, ridge in zip(("west", "east"), w["ridge_s"], strict=True):
            (s0, s1), (u0, u1), z = w[name]["s"], w[name]["u"], w["at"]
            corners = [(s0, u0, z), (s1, u0, z), (s1, u1, z), (s0, u1, z)]
            low, high = ((ridge, u, w["ridge"]) for u in w["hips_u"])
            self.wings[name] = corners, low, high

    def wing(self, name):
        """The four slopes of a wing: south, east, north, west."""
        (a, b, c, d), low, high = self.wings[name]
        return [[a, b, low], [b, c, high, low], [c, d, high], [d, a, low, high]]

    def centre(self):
        """The slopes between the wings, a little into each, and the small ones that end the north
        eave on both sides of the bay."""
        c, w, z = self.r["centre"], self.r["wings"], self.r["centre"]["at"]
        (u0, u1), top = c["u"], (c["ridge_u"], w["ridge"])
        s0, s1 = w["west"]["s"][1] - 0.1, w["east"]["s"][0] + 0.1
        r0, r1 = (s + e for s, e in zip(w["ridge_s"], (0.02, -0.02), strict=True))
        e, back = self.r["bay_ends"], self.r["bay_ends"]["behind"]
        run = u1 - back
        up = z + run * c["slope"]
        (b0, b1), ridge = e["s"], [(r1, *top), (r0, *top)]
        out = [[(s0, u0, z), (s1, u0, z), *ridge]]
        north = [(s1, u1, z), (b1, u1, z), (b1 + run, back, up), (b0 - run, back, up)]
        out.append([*north, (b0, u1, z), (s0, u1, z), *ridge[::-1]])
        out.append([(b0, back, z), (b0, u1, z), (b0 - run, back, up)])
        out.append([(b1, u1, z), (b1, back, z), (b1 + run, back, up)])
        return out

    def eaves(self):
        """The eaves as paths that run to the right as seen from outside: {name: (points, slope,
        closed)}."""
        c, w, z = self.r["centre"], self.r["wings"], self.r["centre"]["at"]
        out = {n: (corners, w["slope"], True) for n, (corners, _, _) in self.wings.items()}
        g = self.r["gutter"]["out"]
        s0, s1 = w["west"]["s"][1] + g, w["east"]["s"][0] - g
        (b0, b1), back = self.r["bay_ends"]["s"], self.r["bay_ends"]["behind"] + 0.02
        (u0, u1), slope = c["u"], c["slope"]
        out["south"] = [(s0, u0, z), (s1, u0, z)], slope, False
        out["north_west"] = [(b0, back, z), (b0, u1, z), (s0, u1, z)], slope, False
        out["north_east"] = [(s1, u1, z), (b1, u1, z), (b1, back, z)], slope, False
        return out


def tiles(hall):
    """All slopes with the round ends of their lowest tiles and the caps on hips and ridges."""
    r, z = hall.r, hall.r["wings"]["at"]
    tops = {n: hall.wing(n) for n in hall.wings} | {"centre": hall.centre()}
    flat, under, rims = [], [], []
    for made in tops.values():
        below, edges = slab(made, r["thick"])
        flat, under, rims = flat + made, under + below, rims + edges
    pieces, t = [], r["eave_tile"]
    for name, (points, slope, closed) in hall.eaves().items():
        path = [*points, points[0]] if closed else points
        for k, (p, q) in enumerate(zip(path, path[1:], strict=False)):
            line = _between(p, q)
            hips = (True, True) if closed else (k > 0, k < len(path) - 2)
            long = math.dist(p, q)
            keep = (lambda s, u: not _hidden(r, s, u)) if name in hall.wings else None
            pieces += tile_ends(line, 0.0, long, z, slope, t, keep, hips)
    c, w = r["cap"], r["wings"]
    caps, ways = [], []
    for corners, low, high in hall.wings.values():
        ways += [[corners[k], [low, low, high, high][k]] for k in range(4)] + [[low, high]]
    cc = r["centre"]
    (b0, b1), (u0, u1) = r["bay_ends"]["s"], (20.42, cc["u"][1])
    rise = (u1 - u0) * cc["slope"]
    ways += [[(b, u1, z), (b + e * (u1 - u0), u0, z + rise)] for b, e in ((b0, -1), (b1, 1))]
    ways.append(
        [(s + e, cc["ridge_u"], w["ridge"]) for s, e in zip(w["ridge_s"], (0.2, -0.2), strict=True)]
    )
    for way in ways:
        caps += lowroof.ridge(way, c["length"], c["radius"], c["high"], parts=3)
    lumps, lids = [], []
    for _, low, high in hall.wings.values():  # a round lump where the hips meet the ridge
        for s, u, h in (low, high):
            shape = [(0.15, h - 0.05), (0.15, h + 0.12), (0.12, h + 0.2), (0.05, h + 0.24)]
            skin, ends = blocks.turned((s, u), shape, 10)
            lumps, lids = lumps + skin, lids + ends
    return [
        ("tile", flat), ("soffit", under), ("shade", rims), *clay(pieces), *clay(caps, "tile"),
        ("round tile", lumps), ("tile", lids),
        ("spout_dark", valleys(hall)),
    ]  # fmt: skip


def _hidden(r, s, u):
    """Whether a place on a wing's eave lies under the roof of the centre."""
    c, w = r["centre"]["u"], r["walls"]["centre"]["s"]
    return c[0] - 0.05 < u < c[1] + 0.05 and w[0] - 0.5 < s < w[1] + 0.5


def _between(p, q):
    return Line(p[:2], math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])))


def valleys(hall):
    """The strips of copper in the valleys between the centre and the wings."""
    r, out = hall.r, []
    v, c, w = r["valley"], r["centre"], r["wings"]
    for name, k, ridge in (("west", 1, w["ridge_s"][0]), ("east", 0, w["ridge_s"][1])):
        s, way = w[name]["s"][k], 1 if name == "west" else -1
        for u in c["u"]:
            top = (ridge + way * 0.12, c["ridge_u"], w["ridge"] + v["over"] - 0.05)
            out += bar([(s, u, c["at"] + v["over"]), top], v["wide"], 0.06)
    return out


def gutters(hall):
    """The hollow copper gutters."""
    r, out = hall.r, []
    o, (z0, z1) = r["gutter"]["out"], (z - r["wings"]["at"] for z in r["gutter"]["z"])
    ring = [
        (-0.03, z0 + 0.03), (0.0, z0), (o - 0.03, z0), (o, z0 + 0.03), (o, z1), (o - 0.02, z1),
        (o - 0.02, z0 + 0.036), (o - 0.036, z0 + 0.012), (0.006, z0 + 0.012),
        (-0.018, z0 + 0.036), (-0.018, z1 + 0.09), (-0.03, z1 + 0.09),
    ]  # fmt: skip
    for points, _, closed in hall.eaves().values():
        at = [p[:2] for p in points]
        z = r["wings"]["at"]
        if closed:
            out += blocks.loop(at, [(x, h + z) for x, h in ring])
        else:
            out += blocks.strip(at, ring, [z] * len(at))
    return [("gutter", out)]


def _outline(w):
    (s0, s1), (u0, u1) = w["s"], w["u"]
    return [(s0, u0), (s1, u0), (s1, u1), (s0, u1)]


def _runs(r):
    """The centre's two walls as paths that run to the right as seen from outside."""
    (s0, s1), (u0, u1) = r["walls"]["centre"]["s"], r["walls"]["centre"]["u"]
    return [(s0 - 0.2, u0), (s1 + 0.2, u0)], [(s1 + 0.2, u1), (s0 - 0.2, u1)]


def _box(o0, o1, z0, z1):
    return [(o0, z0), (o1, z0), (o1, z1), (o0, z1)]


def eaves(r):
    """What lies under the tiles: the white mould on top of the walls, the dark boards over it, the
    brackets that stand on it and the beam they carry."""
    m, f, b = r["bed_mould"], r["frieze_top"], r["brackets"]
    (z0, z1), o = m["z"], m["out"]
    mould = [(-0.004, z0), (0.015, z0), (0.03, z0 + 0.03), (o, z1 - 0.03), (o, z1), (-0.004, z1)]
    white, dark = [], []
    walls = r["walls"]
    (d0, d1, top), low = b["purlin"], b["z"][1] - 0.01
    for name in ("west", "east"):
        ring = _outline(walls[name])
        white += blocks.loop(ring, mould)
        dark += blocks.loop(ring, _box(-0.3, 0.0, z1 - 0.04, f["wings"]))
        reach = b["reach"]["wings"]
        dark += blocks.loop(ring, _box(reach - d0, reach - d1, low, top))
    south, north = _runs(r)
    reach = b["reach"]["centre"]
    beam = _box(reach - d0, reach - d1, low + 0.016, top - 0.06)
    boards = {k: _box(-0.3, 0.0, z1 - 0.04, f[k]) for k in ("south", "north")}
    b0, b1 = walls["bay"]
    low = [(x, z - 0.02) for x, z in mould]  # clear of the wings' where they meet
    white += blocks.strip(south, low) + blocks.strip(north, low)
    ends = [[north[0], (b1, north[0][1])], [(b0, north[0][1]), north[1]]]
    for k, way in (("south", south), *(("north", end) for end in ends)):
        dark += blocks.strip(way, boards[k])
    e0, e1, u = *r["bay_ends"]["s"], north[0][1]
    for way in (south, [north[0], (e1 + 0.3, u)], [(e0 - 0.3, u), north[1]]):
        dark += blocks.strip(way, beam)
    return [("wall", white), ("soffit", dark)]


def brackets(r):
    """One arm on each side of every window and one across each corner: (those that photographs
    show, those of the south and east eaves, which repeat them)."""
    b, walls, seen, unseen = r["brackets"], r["walls"], [], []
    z0, z1 = b["z"]

    def arm(p, degrees, reach):
        """An arm from the point p on a wall that runs toward `degrees`."""
        ring = [
            (-0.05, z0), (reach - 0.14, z0), (reach - 0.11, z0 + 0.05), (reach - 0.03, z0 + 0.06),
            (reach, z0 + 0.1), (reach, z1), (-0.05, z1),
        ]  # fmt: skip
        return lowroof.bracket(Line(p, degrees), 0.0, b["wide"], ring)

    for side, k, way in (("south", 0, 0), ("north", 1, 180)):
        for name, at in b[side].items():
            reach = b["reach"]["centre" if name == "centre" else "wings"]
            for s in at:
                out = unseen if side == "south" else seen
                out += arm((s, walls[name]["u"][k]), way, reach)
    far = b["reach"]["wings"]
    for name, outer, inner in (("west", 0, 1), ("east", 1, 0)):
        s = walls[name]["s"]
        out = unseen if name == "east" else seen
        for u in b["ends_u"]:
            out += arm((s[outer], u), 270 if outer == 0 else 90, far)
        for u in b["court_u"]:
            out = unseen if u < walls["centre"]["u"][0] else seen
            out += arm((s[inner], u), 270 if inner == 0 else 90, far)
        for i, p in enumerate(_outline(walls[name])):  # from the south-west corner on
            out = unseen if i < 2 else seen
            out += arm(p, 90 * i - 45, far * math.sqrt(2) - 0.05)
    u = walls["centre"]["u"][1]
    for s, e in zip(r["bay_ends"]["s"], (-1, 1), strict=True):
        seen += arm((s + e * 0.9, u), 225 if e > 0 else 135, 1.13)
    return seen, unseen


def downspouts(r):
    """The pipes from the gutters back to the walls and down them, copper green at the top and
    brown below, with the collars that hold them."""
    d, walls, out = r["downspouts"], r["walls"], {}
    off, radius, z = d["off"], d["radius"], r["gutter"]["z"][0]
    middle = (r["gutter"]["out"] - 0.03) / 2  # of the gutter, out from the edge of the roof
    eaves = r["wings"] | {"centre": r["centre"]}
    c, east, west = walls["centre"], walls["east"], walls["west"]
    north, back = (
        [{**d[k], "green_above": z1} for z1 in d[k]["green_above"]] for k in ("north", "returns")
    )
    runs = [((s, c["u"][1]), 180, run, ("centre", "u", 1))
            for s, run in zip(d["north"]["s"], north, strict=True)]  # fmt: skip
    runs += [((s, c["u"][0]), 0, d["south"], ("centre", "u", 0)) for s in d["south"]["s"]]
    runs += [((west["s"][0], u), 270, d["west"], ("west", "s", 0)) for u in d["west"]["u"]]
    runs += [((w["s"][k], run["u"]), way, run, (name, "s", k))
             for run, (w, k, way, name) in zip(
                 back, ((west, 1, 90, "west"), (east, 0, 270, "east")), strict=True)]  # fmt: skip
    at = d["court_side_of_east_wing"]
    runs.append(((east["s"][0], at["u"]), 270, at, ("east", "s", 0)))
    for p, degrees, run, (name, axis, k) in runs:
        line = Line(p, degrees)
        o = abs(eaves[name][axis][k] - walls[name][axis][k]) + middle
        green = run.get("green_above", d["green_above"])
        way = [(o, z + 0.03), (o, z - 0.1), (off, z - 0.62), (off, green)]
        dark = run.get("look") == "dark"
        for points, key in (
            (way, "spout_dark" if dark else "gutter"),
            ([(off, green), (off, run["foot"])], "spout_dark" if dark else "spout"),
        ):
            path = [(*line.at(0, -x), h) for x, h in points]
            skin, ends = lowroof.pipe(lowroof.rounded(path, 0.08), radius, 8)
            out.setdefault("round " + key, []).extend(skin)
            out.setdefault(key, []).extend(ends)
        h = z - 0.75
        while h > run["foot"] + 0.2:
            ring = _box(-0.03, off + radius + 0.015, h, h + 0.035)
            key = "spout_dark" if dark else "gutter" if h > green else "spout"
            out.setdefault(key, []).extend(lowroof.bracket(line, 0.0, 0.17, ring))
            h -= d["collars"]
    return list(out.items())


def parts(r):
    """The roofs, their eaves, the dormers and the things that stand on the slopes."""
    hall, (arms, far_arms) = Hall(r), brackets(r)
    return [
        ("_tiles", tiles(hall), []),
        ("_eaves", [*eaves(r), ("soffit", arms), *gutters(hall), *downspouts(r)], []),
        ("_south_and_east_brackets_UNVERIFIED", [("soffit", far_arms)], []),
        ("_dormers", dormers.made(r), []),
        ("_things_UNVERIFIED", rooftop.made(r), rooftop.rods(r)),
    ]
