"""The Energy Plant's hall: white precast walls with thin joints, piers with red caps, pink stone at
the foot, a sloped red hood between every two piers, raised arches under them, and the white deck
deep behind the parapet.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out.
"""

from collections import defaultdict

from facade import blocks, seams
from facade.lines import Line, grown
from facade.mass import Mass, upright
from facade.patchwork import Piece, arched, skin
from facade.steelwork import solid

IN = 0.03  # m: how far a solid on a wall reaches into it
# mass.py names a block's sides for a front that looks east; this front looks south
BLOCK = {"south": "east", "east": "north", "north": "west", "west": "south"}


def line(p, side):
    """The wall of a side as seen from outside, and its length."""
    s, u = p["s"][1], p["u"][1]
    walls = {
        "south": (Line((0, 0), 0), s),
        "east": (Line((s, 0), 90), u),
        "north": (Line((s, u), 180), s),
        "west": (Line((0, u), 270), u),
    }
    return walls[side]


def along(p, side, span):
    """A span on a wall, given by s or u, as values of the line's `a` from left to right."""
    long = line(p, side)[1]
    return tuple(span) if side in ("south", "east") else (long - span[1], long - span[0])


def body(p):
    """The walls with their joints, the door and the roller door of the east end, and the deck."""
    mass = Mass(p["s"], p["u"], (p["foot"], p["coping"] - 0.04))
    for side in ("south", "east", "north", "west"):
        long = line(p, side)[1]
        for z in p["joints"]:
            mass.patch(BLOCK[side], (0.05, long - 0.05), (z - 0.01, z + 0.01), 0.016, "joint")
    for a in p["north"]["seams"]:
        mass.patch(
            BLOCK["north"], (a - 0.01, a + 0.01), (p["joints"][0], p["joints"][-1]), 0.016, "joint"
        )
    e, east = p["east_openings"], BLOCK["east"]
    door, roll = e["door"], e["roller"]
    (u0, u1), (z0, z1), d = door["u"], door["z"], door["deep"]
    mass.patch(east, (u0, u1), (z0, z1), 0.03, "tan")
    mass.patch(east, (u0 + 0.05, u1 - 0.05), (z0 + 0.02, z1 - 0.05), d, "tan")
    (u0, u1), (z0, z1), d, f = roll["u"], roll["z"], roll["deep"], roll["frame"]
    mass.patch(east, (u0 - f, u1 + f), (z0, z1 + f), 0.02, "tan")
    mass.patch(east, (u0, u1), (z0, z1), d, "roller")
    n = round((z1 - z0) / 0.25)
    for i in range(1, n):
        z = z0 + (z1 - z0) * i / n
        mass.patch(east, (u0, u1), (z - 0.012, z + 0.012), d + 0.016, "louvre")
    mass.patch(east, (u0, u1), (z0, z0 + 0.06), d - 0.03, "caution")
    made = mass.faces("wall", "deck", p["parapet"], p["deck"])
    for ring in made.pop("deck"):
        flat = max(q[2] for q in ring) - min(q[2] for q in ring) < 1e-6
        made.setdefault("membrane" if flat else "parapet", []).append(ring)
    t, u = p["parapet"], p["u"][1]
    made["membrane"] += blocks.box(
        (t - IN, p["strip"]["s"]), (t - IN, u - t + IN), (p["deck"] - IN, p["strip"]["z"])
    )
    made["red"] = blocks.loop(
        mass.ring,
        [
            (-t - 0.03, p["coping"] - 0.05),
            (0.03, p["coping"] - 0.05),
            (0.03, p["coping"]),
            (-t - 0.03, p["coping"]),
        ],
    )
    return made


def cellar(p):
    """The wall under the west front, seen from the open pit beside it."""
    q = p["pit"]
    return blocks.box((0.02, 0.6), q["u"], (q["foot"], p["foot"] + 0.1))


def pier_rings(p, i):
    """The outlines of the piers in plan, `i` deep into the wall: an L at each corner, a block
    between two hoods."""
    (_, s), (_, u), o, w = p["s"], p["u"], p["pier"]["out"], p["pier"]["corner"]
    corner = [(-o, -o), (w, -o), (w, i), (i, i), (i, w), (-o, w)]
    rings = [corner]
    rings.append([(u_, v) for u_, v in [(s - b, a) for a, b in corner]])
    rings.append([(s - a, u - b) for a, b in corner])
    rings.append([(b, u - a) for a, b in corner])
    for side in ("south", "east", "west"):
        wall = line(p, side)[0]
        for span in p["piers"][side]:
            a0, a1 = along(p, side, span)
            rings.append([wall.at(a0, -o), wall.at(a1, -o), wall.at(a1, i), wall.at(a0, i)])
    return rings


def piers(p):
    """Every pier in courses with an open joint between them, and its red cap."""
    out, top = defaultdict(list), p["pier_top"] - 0.04
    stops = [p["foot"] + 0.2, *p["joints"], top]
    for ring in pier_rings(p, p["parapet"] + 0.06):  # the head, over the coping and as deep
        out["wall"] += solid(ring, p["coping"] - 0.03, top)
        out["red"] += solid(grown(ring, p["pier"]["cap"]), top - 0.02, p["pier_top"])
    stops[-1] = p["coping"] - 0.03
    for ring in pier_rings(p, p["parapet"] / 2):
        for i, (lo, hi) in enumerate(zip(stops, stops[1:], strict=False)):
            out["wall"] += solid(
                ring, lo + (0.01 if i else 0), hi - (0.01 if i < len(stops) - 2 else 0)
            )
        inner = blocks.drawn_in(ring, [0.016] * len(ring))
        out["joint"] += solid(inner, stops[1] - 0.05, stops[-2] + 0.05)
    return out


def prism(wall, a, section):
    """A closed bar along a wall between two values of `a`; `section` is an anticlockwise ring of
    (out from the wall, z)."""
    low, high = ([(*wall.at(x, -o), z) for o, z in section] for x in a)
    n = len(section)
    sides = [[low[(i + 1) % n], low[i], high[i], high[(i + 1) % n]] for i in range(n)]
    return [low, high[::-1], *sides]


def hood(p, wall, a):
    """One hood: the sloped sheet with its standing seams, the band at its head, the lip, and the
    seams on both cheeks."""
    h = p["hood"]
    o, z, f, t, k = h["out"], h["lip"], h["fascia"], h["top"], h["at_top"]
    section = [(-IN, z - f), (o, z - f), (o, z), (k, t), (-IN, t)]
    red = prism(wall, a, section)
    ring = [
        (*wall.at(x, -d), v) for x, d, v in ((a[0], o, z), (a[1], o, z), (a[1], k, t), (a[0], k, t))
    ]
    seam = seams.ribs(ring, h["seam"], 0.03, 0.045, 0.02)
    red += prism(
        wall,
        (a[0] - 0.02, a[1] + 0.02),
        [
            (-IN, t - 0.05),
            (k + 0.03, t - 0.05),
            (k + 0.03, p["coping"] + 0.02),
            (-IN, p["coping"] + 0.02),
        ],
    )
    for d in (0.36, 0.7, 1.04):
        head = t - (d - k) * (t - z) / (o - k) - 0.03
        for x in (a[0], a[1]):
            seam += prism(
                wall,
                (x - 0.018, x + 0.018),
                [
                    (d - 0.012, z - f + 0.016),
                    (d + 0.012, z - f + 0.016),
                    (d + 0.012, head),
                    (d - 0.012, head),
                ],
            )
    return red, seam


def arch(p, side, middle):
    """The raised band round an arch, down to the ground on both sides."""
    wall, r = line(p, side)[0], p["arch"]
    c = sum(along(p, side, (middle, middle))) / 2
    half, foot = r["inner"] / 2, p["foot"] + 0.2
    inner = arched(c - half, c + half, foot, r["crown"], 24)
    outer = arched(c - half - r["band"], c + half + r["band"], foot, r["crown"] + r["band"], 24)
    ring = [outer[0], inner[0], *inner[2:][::-1], inner[1], *outer[1:]]
    return skin(wall, [Piece(ring, -r["out"], "wall")], IN)


def louvre(p, middle):
    """The white slats that fill an arch of the east end, on their dark ground."""
    wall, r, v = line(p, "east")[0], p["arch"], p["louvre"]
    half, foot = r["inner"] / 2 + 0.02, v["foot"]
    spring, ground = (
        r["crown"] - r["inner"] / 2,
        arched(middle - half, middle + half, foot, r["crown"] + 0.02, 24),
    )
    slot = skin(wall, [Piece(ground, -0.02, "slot")], IN, "slot")
    slats, z = [], foot + 0.02
    while z < r["crown"] - 0.12:
        rise = max(0.0, z + v["pitch"] - spring)
        w = (half**2 - rise**2) ** 0.5
        a0, a1 = middle - w, middle + w
        slats += prism(wall, (a0, a1), [(0.0, z), (0.06, z), (0.06, z + 0.05), (0.0, z + 0.088)])
        z += v["pitch"]
    slats += upright(
        wall,
        [
            (middle - half, foot - 0.07),
            (middle + half, foot - 0.07),
            (middle + half, foot + 0.01),
            (middle - half, foot + 0.01),
        ],
        (-0.1, IN),
    )
    return slot["slot"], [*slats, *slot.get("round slot", [])]


def stone_spans(p, side):
    """Where a wall has its pink stone, as (a0, a1, how far the ground stands out there): between
    the arches, stepping out round every pier."""
    long, o, w = line(p, side)[1], p["pier"]["out"], p["pier"]["corner"]
    r = p["arch"]
    half = r["inner"] / 2 + r["band"]
    gaps = [along(p, side, (m - half, m + half)) for m in p["arches"].get(side, ())]
    if side == "east":
        gaps.append(
            (
                p["piers"]["east"][0][1] + p["stone"]["out"],
                p["east_openings"]["roller"]["u"][1] + 0.12,
            )
        )
    out, e = p["stone"]["out"], []
    marks = [(-o, w)] + sorted(along(p, side, v) for v in p["piers"].get(side, ()))
    marks.append((long - w, long + o))
    at = None
    for a0, a1 in marks:
        a0, a1 = a0 - out, a1 + out
        if side in ("east", "west"):  # the stone of the long sides runs round the corners
            a0, a1 = (IN, a1) if a0 < 0 else (a0, a1 if a1 < long else long - IN)
        if at is not None:
            e.append((at, a0, 0.0))
        e.append((a0, a1, o))
        at = a1
    cut = []
    for a0, a1, base in e:
        parts = [(a0, a1)]
        for g0, g1 in gaps:
            parts = [
                q
                for b0, b1 in parts
                for q in ((b0, min(b1, g0)), (max(b0, g1), b1))
                if q[1] - q[0] > 0.02
            ]
        cut += [(b0, b1, base) for b0, b1 in parts]
    return cut


def stone(p, side):
    """The stone course at the foot of a wall and its cap."""
    wall, t, made = line(p, side)[0], p["stone"], defaultdict(list)
    out, tall = t["cap"]
    for a0, a1, base in stone_spans(p, side):
        section = [
            (-IN, p["foot"] + 0.1),
            (base + t["out"], p["foot"] + 0.1),
            (base + t["out"], t["top"] - tall),
            (-IN, t["top"] - tall),
        ]
        made["stone"] += prism(wall, (a0, a1), section)
        cap = [
            (-IN, t["top"] - tall),
            (base + out, t["top"] - tall),
            (base + out, t["top"] - 0.02),
            (base + out - 0.03, t["top"]),
            (-IN, t["top"]),
        ]
        made["stonecap"] += prism(wall, (a0, a1), cap)
    return made


def north(p):
    """What the plain north wall carries: three scuppers and the long cable tray."""
    wall, long = line(p, "north")
    n, made = p["north"], defaultdict(list)
    z0, z1 = n["scupper"]
    for s in n["scuppers"]:
        a = long - s
        made["dark"] += upright(
            wall, [(a - 0.17, z0), (a + 0.17, z0), (a + 0.17, z1), (a - 0.17, z1)], (-0.02, IN)
        )
    t = n["tray"]
    a0, a1 = along(p, "north", t["s"])
    made["steel"] += prism(
        wall,
        (a0, a1),
        [
            (0.12, t["z"]),
            (0.12 + t["wide"], t["z"]),
            (0.12 + t["wide"], t["z"] + 0.1),
            (0.12, t["z"] + 0.1),
        ],
    )
    k = round((a1 - a0) / 2.6)
    for i in range(k + 1):
        a = a0 + 0.2 + (a1 - a0 - 0.4) * i / k
        made["steel"] += prism(
            wall,
            (a - 0.03, a + 0.03),
            [
                (-IN, t["z"] - 0.07),
                (0.15 + t["wide"], t["z"] - 0.07),
                (0.15 + t["wide"], t["z"] + 0.01),
                (-IN, t["z"] + 0.01),
            ],
        )
    return made


def put(out, *more):
    for made in more:
        for key, faces in made.items():
            out[key] += faces
    return out


def parts(p):
    out = put(defaultdict(list), body(p), piers(p), north(p))
    west = defaultdict(list, {"parapet": cellar(p)})
    for side, spans in p["hoods"].items():
        for span in spans:
            red, seam = hood(p, line(p, side)[0], along(p, side, span))
            put(out, {"red": red, "seam": seam})
    for side, middles in p["arches"].items():
        for m in middles:
            put(west if side == "west" else out, arch(p, side, m))
    for m in p["arches"]["east"]:
        slot, slats = louvre(p, m)
        put(out, {"slot": slot, "louvre": slats})
    for side in ("south", "east", "north", "west"):
        put(west if side == "west" else out, stone(p, side))
    return [
        ("", list(out.items()), []),
        ("_west_front_UNVERIFIED", list(west.items()), []),
    ]
