"""The west annex of Russ Hall: a low block of stained cast stone whose front bows out in a true arc
between two flat bays, with dark gridded windows, a moulded cornice under a pale metal edge, a
quatrefoil in relief and the hall's name in bronze.

Pure: `parts` gives [(label, [(material key, faces), ...], rods), ...]; faces are rings of (s, u, z)
in the building's frame that look out. The numbers are in annex.json.
"""

import math

from facade import blocks, patchwork
from facade.lines import Line
from facade.masonry import prism
from facade.patchwork import Piece, arc, around, box

from . import inscription

LAP = 0.02  # m: how far a window runs into the piers and lintels round it


class Bow:
    """The bowed face as a wall: `a` runs along its arc from its middle to the right as seen from
    outside, which is to the south, and `d` into it."""

    def __init__(self, centre, radius):
        self.centre, self.radius = centre, radius

    def at(self, a, d=0.0):
        t, r = a / self.radius, self.radius - d
        return self.centre[0] - r * math.cos(t), self.centre[1] - r * math.sin(t)


def _outline(p, back=0.0):
    """The annex's outline, anticlockwise, with its flat bays `back` behind the face of the piers,
    and the number of the first of its points on the bow."""
    (s0, s1), (u0, u1), b = p["outline"]["s"], p["outline"]["u"], p["bow"]
    face = Bow(b["centre"], b["radius"])
    half = b["radius"] * math.acos((b["centre"][0] - s0) / b["radius"])
    n = b["facets"]
    bow = [face.at(-half + 2 * half * k / n) for k in range(n + 1)]
    ring = [(s0 + back, u0 + back), (s1 + p["laps"], u0 + back), (s1 + p["laps"], u1 - back)]
    ring.append((s0 + back, u1 - back))
    ends = [(s0 + back, bow[0][1]), (s0 + back, bow[-1][1])] if back else []
    return [*ring, *ends[:1], *bow, *ends[1:]]


def _grid(line, a, z, panes, d, bar, stout):
    """A dark window of `panes` (columns, rows) as a closed slab, its middle post `stout`."""
    (a0, a1), (z0, z1), (nx, nz) = a, z, panes
    wide = (a1 - a0 - 2 * bar - stout - (nx - 2) * bar) / nx
    left, lefts = a0 + bar, []
    for k in range(nx):
        lefts.append(left)
        left += wide + (stout if k == nx // 2 - 1 else bar)
    tall = (z1 - z0 - (nz + 1) * bar) / nz
    lights = [
        box(x, x + wide, y, y + tall)
        for x in lefts
        for y in (z0 + bar + k * (tall + bar) for k in range(nz))
    ]
    pieces = [Piece(r, d, "black") for r in around(box(a0, a1, z0, z1), lights)]
    pieces += [Piece(r, d + 0.05, "glass") for r in lights]
    return list(patchwork.skin(line, pieces, d + 0.12, "black").items())


def _door(line, a, z, w):
    """The north entrance: two leaves of three panes between side lights, a transom over them."""
    (a0, a1), (z0, z1), side, bar = a, z, w["side_lights"], 0.035
    d, mid, rails = w["recess"], (a0 + a1) / 2, w["rails"]
    left, right = a0 + side, a1 - side
    columns = [
        (a0 + 0.07, left - bar), (left + bar, mid - bar), (mid + bar, right - bar),
        (right + bar, a1 - 0.07),
    ]  # fmt: skip
    cells = []
    for k, (x0, x1) in enumerate(columns):
        leaf = 0.09 if k in (1, 2) else 0.0  # the stiles of the two leaves
        heights = [z0 + 0.12 + leaf, *rails, z1 - 0.07 + bar]
        for n, (low, high) in enumerate(zip(heights, heights[1:], strict=False)):
            e = leaf if n < len(rails) else 0.0
            top = high - bar - (leaf if n == len(rails) - 1 else 0.0)
            cells.append((x0 + e, x1 - e, low + (bar if n else 0.0), top))
    lights = [box(*c) for c in cells]
    pieces = [Piece(r, d, "black") for r in around(box(a0, a1, z0, z1), lights)]
    pieces += [Piece(r, d + 0.05, "glass") for r in lights]
    return list(patchwork.skin(line, pieces, d + 0.12, "black").items())


def _bow_window(p):
    """The ribbon in the bow: glass in flat facets, rails that follow them, a post at each joint."""
    w, b = p["windows"]["bow"], p["bow"]
    face, (nx, nz), (z0, z1) = Bow(b["centre"], b["radius"]), w["panes"], w["z"]
    half, d, bar = b["radius"] * math.asin(w["half"] / b["radius"]), w["deep"], w["bar"]
    way = [face.at(-half + 2 * half * k / nx) for k in range(nx + 1)]
    glass = blocks.strip(way, _flat(-d - 0.12, -d - 0.05, z0 - 0.05, z1 + LAP))
    dark, tall = [], (z1 - z0) / nz
    for k in range(nz + 1):
        e = bar if k in (0, nz) else bar / 2
        low, high = z0 + k * tall - e, z0 + k * tall + e
        dark += blocks.strip(way, _flat(-d - 0.1, -d, max(low, z0 - 0.045), min(high, z1 + LAP)))
    for k in range(nx + 1):
        a = -half + 2 * half * k / nx
        post = 0.045 if k in (0, nx // 2, nx) else 0.03
        ring = [face.at(a + x, y) for x, y in ((-post, d - 0.02), (-post, d + 0.11),
                                              (post, d + 0.11), (post, d - 0.02))]  # fmt: skip
        dark += prism(ring[::-1], z0 - 0.045, z1 + LAP - 0.004)
    return [("glass", glass), ("black", dark)]


def _flat(o0, o1, z0, z1):
    return [(o0, z0), (o1, z0), (o1, z1), (o0, z1)]


def _head(p):
    """The height of the tallest opening: from here on the wall is whole."""
    return max(
        [
            p["north_door"]["z"][1],
            *(w["z"][1] for w in p["windows"].values() if isinstance(w, dict)),
        ]
    )


def _posts(p):
    """The piers between the windows and the lintels over the flat ones."""
    (s0, s1), (u0, u1), deep, w = p["outline"]["s"], p["outline"]["u"], p["pier"], p["windows"]
    foot, sill, top = p["foot"] + 0.02, p["sill"]["z"][1], _head(p)
    west, south, north = w["west"], w["south"], w["north"]
    door = p["north_door"]
    spans_u = [(u0, west["u"][0][0]), (west["u"][0][1], p["bow"]["u"][0]),
               (p["bow"]["u"][1], west["u"][1][0]), (west["u"][1][1], u1)]  # fmt: skip
    out = []
    corner = p["corner"]
    out += blocks.box((s0, south["s"][0][0]), (u0, west["u"][0][0]), (foot, top))
    out += blocks.box((s0, door["s"][0]), (west["u"][1][1], u1), (foot, top))
    for a in spans_u[1:3]:
        out += blocks.box((s0, s0 + deep), a, (foot, top))
    for a in ((south["s"][0][1], south["s"][1][0]), (south["s"][1][1], s1 + corner)):
        out += blocks.box(a, (u0, u0 + deep), (foot, top))
    for a in ((door["s"][1], north["s"][0]), (north["s"][1], s1 + corner)):
        out += blocks.box(a, (u1 - deep, u1), (foot, top))
    for u in west["u"]:
        out += blocks.box((s0, s0 + deep), u, (west["z"][1], top))
    for s in south["s"]:
        out += blocks.box(s, (u0, u0 + deep), (south["z"][1], top))
    if north["z"][1] < top:
        out += blocks.box(north["s"], (u1 - deep, u1), (north["z"][1], top))
    front = _outline(p)[4:]  # the lintel over the bowed window
    out += prism(
        [*front, (s0 + deep, front[-1][1]), (s0 + deep, front[0][1])],
        p["windows"]["bow"]["z"][1],
        top,
    )
    if door["z"][1] < top:
        out += blocks.box(door["s"], (u1 - deep, u1), (door["z"][1], top))
    out += blocks.box(door["s"], (u1 - deep, u1), (sill - 0.05, door["z"][0]))
    return out


def _windows(p):
    (s0, _), (u0, u1), w = p["outline"]["s"], p["outline"]["u"], p["windows"]
    west, south, north = Line((s0, 0), 270), Line((0, u0), 0), Line((0, u1), 180)
    out = []

    def one(line, a, k, deep):
        z = p["sill"]["z"][1] - LAP, k["z"][1] + LAP
        return _grid(line, (a[0] - LAP, a[1] + LAP), z, k["panes"], deep, w["bar"], w["stout"])

    for u in w["west"]["u"]:
        out += one(west, (-u[1], -u[0]), w["west"], w["west"]["recess"])
    for s in w["south"]["s"]:
        out += one(south, s, w["south"], w["south"]["recess"])
    s = w["north"]["s"]
    out += one(north, (-s[1], -s[0]), w["north"], w["north"]["recess"])
    d = p["north_door"]
    a = -d["s"][1] - LAP, -d["s"][0] + LAP
    return out + _door(north, a, (d["z"][0] - LAP, d["z"][1] + LAP), d)


def _sills(p):
    """The sills, which stand out from the wall and are bevelled on top."""
    k, w, b = p["sill"], p["windows"], p["bow"]
    (z0, z1), o, (s0, _), (u0, u1) = k["z"], k["out"], p["outline"]["s"], p["outline"]["u"]
    ring = [(-0.12, z0), (o - 0.01, z0), (o, z0 + 0.02), (o, z1 - 0.05), (0.0, z1), (-0.12, z1)]
    out = []
    for u in w["west"]["u"]:
        out += blocks.strip([(s0, u[1]), (s0, u[0])], ring)
    for s in w["south"]["s"]:
        out += blocks.strip([(s[0], u0), (s[1], u0)], ring)
    s = w["north"]["s"]
    out += blocks.strip([(s[1], u1), (s[0], u1)], ring)
    face, half = (
        Bow(b["centre"], b["radius"]),
        b["radius"] * math.asin(w["bow"]["half"] / b["radius"]),
    )
    n = b["facets"]
    way = [face.at(-half + 2 * half * i / n) for i in range(n + 1)]
    return out + blocks.strip(way, ring)


def _quatrefoil(p):
    """The relief on the bow: four lobes round a shield with hollow sides, a ring in its middle."""
    r, b = p["relief"], p["bow"]
    face, half, lobe, (r0, r1), z = (
        Bow(b["centre"], b["radius"]),
        r["half"],
        r["lobe"],
        r["ring"],
        r["z"],
    )
    c, a0 = half - lobe, -(r["u"] - b["centre"][1])
    hollow = c - lobe  # the radius of the hollow sides
    lobes, shield, ways = [], [], ((0, -1), (1, 0), (0, 1), (-1, 0))
    for k, (x, y) in enumerate(ways):
        nx, ny = ways[(k + 1) % 4]
        turn = 90 * k - 90
        lobes.append(arc((x * c, y * c), lobe, turn - 90, turn + 90, 10))
        side = arc(((x + nx) * c, (y + ny) * c), hollow, turn + 270, turn + 180, 6)
        shield += [lobes[-1][0], lobes[-1][-1], *side[1:-1]]
    outer, inner = arc((0, 0), r1, 0, 360, 24)[:-1], arc((0, 0), r0, 0, 360, 24)[:-1]
    pieces = [Piece(q, -0.03, "cast") for q in lobes]
    pieces += [Piece(q, -0.045, "cast") for q in around(shield, [outer])]
    pieces += [Piece(q, -0.065, "cast") for q in around(outer, [inner])]
    pieces.append(Piece(inner, -0.045, "cast"))
    moved = [Piece([(a0 + x, z + y) for x, y in q.ring], q.d, q.what) for q in pieces]
    return list(patchwork.skin(face, moved, 0.05, "cast").items())


def shell(p):
    """The body under the sills, the wall over the windows, the roof and what runs round it."""
    c, k = p["cornice"], p["coping"]
    whole, low = _outline(p), _outline(p, p["panel"])
    top = _head(p)
    stone = prism(low, p["foot"], p["sill"]["z"][1] - 0.02) + prism(whole, top, k["z"][0])
    (z0, z1), o = c["z"], c["out"]
    stone += blocks.loop(whole, [
        (-0.05, z0), (0.02, z0), (0.025, z0 + 0.03), (0.035, z0 + 0.09), (0.07, z0 + 0.14),
        (o - 0.01, z0 + 0.17), (o - 0.01, z0 + 0.2), (o, z0 + 0.21), (o, z1 - 0.004),
        (-0.05, z1 - 0.004),
    ])  # fmt: skip
    (z0, z1), o = k["z"], k["out"] + c["out"] - 0.1
    metal = blocks.loop(whole, [
        (-0.3, z0), (o + 0.02, z0 - 0.025), (o + 0.035, z0 - 0.025), (o + 0.035, z1 - 0.02),
        (-0.05, z1 + 0.02), (-0.3, z1),
    ])  # fmt: skip
    (s0, s1), (u0, u1) = p["outline"]["s"], p["outline"]["u"]
    dark = prism(blocks.drawn_in(whole, [0.25] * len(whole)), z0 - 0.1, p["roof"])
    # the core behind the windows, which no one sees: it keeps daylight out of the joints
    core = blocks.box((s0 + 0.8, s1), (u0 + 0.8, u1 - 0.85), (p["sill"]["z"][1] - 0.05, top + 0.05))
    v = p["roof_unit"]
    z = p["roof"] - 0.05, v["top"]
    unit = blocks.box(v["s"], v["u"], z)
    s, u = ((x + y) / 2 for x, y in (v["s"], v["u"]))
    skin, lids = blocks.turned(
        (s, u), [(0.42, z[1] - 0.05), (0.42, z[1] + 0.06), (0.36, z[1] + 0.08)]
    )
    return [("cast", stone), ("flashing", metal), ("roofing", dark), ("black", core),
            ("unit", unit + lids), ("round unit", skin)]  # fmt: skip


def parts(p):
    """The stone body, its windows, and what is fixed to its front."""
    b, t = p["bow"], p["letters"]
    face = Bow(b["centre"], b["radius"])
    middle = -(t["u"] - b["centre"][1])
    a = middle - t["half"], middle + t["half"]
    bronze = inscription.words(face, a, t["z"], (0.02, 0.05), t["text"])
    f = p["flood_lamp"]
    s, u = face.at(-(f["u"] - b["centre"][1]), -f["out"])
    lamp = blocks.box((s, s + f["out"] + 0.05), (u - f["wide"] / 2, u + f["wide"] / 2), f["z"])
    front = [("bronze", bronze), ("black", lamp), *_quatrefoil(p), ("cast", _sills(p))]
    return [
        ("_walls", [*shell(p), ("cast", _posts(p))], []),
        ("_windows", [*_windows(p), *_bow_window(p)], []),
        ("_front", front, []),
    ]
