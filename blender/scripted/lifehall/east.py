"""Life Hall's east side on the service lane: the walls of windows of the brick block and of the
glazed wing, the columns that carry the storeys over the drive, doors, steps, rails, machines and
meters. The numbers are in east.json. Pure."""

import math

from facade import blocks, masonry, relief, steelwork
from facade.lines import Line
from facade.relief import Patch


def grid(n, a):
    """The patches of a wall of windows: its frame, and in every bay between two `posts` (whose
    places along the wall `a` gives) the `rows` (what, from, to). `over` puts other things into
    single bays, `bars` adds a rail there and `split` an upright bar in the middle of each."""
    half, posts = n["bar"] / 2, [a(p) for p in n["posts"]]
    bays = [(p + half, q - half) for p, q in zip(posts, posts[1:], strict=False)]
    out = [Patch(posts[0] - half, posts[-1] + half, *n["z"], 0.0, n["frame"])]
    for bay in bays:
        out += [Patch(*bay, z0, z1, n["deep"], what) for what, z0, z1 in n["rows"]]
    for k, what, z0, z1 in n.get("over", ()):
        back = n["deep"] if what == "glass" else n["deep"] - 0.02
        out.append(Patch(*bays[k], z0, z1, back, what))
    for z, which in n.get("bars", ()):
        out += [Patch(*bays[k], z - 0.035, z + 0.035, 0.02, n["frame"]) for k in which]
    if "split" in n:
        for p, q in bays:
            out.append(
                Patch((p + q) / 2 - 0.025, (p + q) / 2 + 0.025, *n["split"], 0.05, n["frame"])
            )
    return out


def front(n):
    """A wall of windows that looks east, as a thin closed body before the building's own."""
    (s, u), t = n["line"], n["thick"]
    first, last = s - n["posts"][0] - n["bar"] / 2, s - n["posts"][-1] + n["bar"] / 2
    ring = [(s - last, u), (s - first, u), (s - first, u + t), (s - last, u + t)]
    line, long = blocks.side(ring, 2)
    skin = relief.skin(line, (0.0, long), n["z"], grid(n, lambda p: s - first - p))
    made = blocks.shell(ring, *n["z"], {2: skin})
    names = {"wall": n["frame"], "dark": n["frame"]}
    return [(names.get(key, key), faces) for key, faces in made.items()]


def steps(n, line):
    """A landing and steps straight down from it, as one body."""
    d = n["deep"]
    ring = [(0.0, n["foot"]), (0.0, n["top"]), (-d, n["top"])]
    for i in range(1, n["steps"] + 1):
        z = n["top"] - i * n["rise"]
        ring += [(-d, z), (-d - n["going"], z)]
        d += n["going"]
    ring.append((-d, n["foot"]))
    rows = [[(*line.at(a, d), z) for d, z in ring] for a in n["a"]]
    k = len(ring)
    sides = [[rows[0][i], rows[1][i], rows[1][(i + 1) % k], rows[0][(i + 1) % k]] for i in range(k)]
    return [("stone", [*[r[::-1] for r in sides], rows[0][::-1], rows[1]])]


def _step_rails(n):
    """A rail on both sides of the steps: level over the landing, then down with them."""
    line, high, out = Line(n["line"], n["toward"]), n["rail"], []
    low, run = n["top"] - n["steps"] * n["rise"], n["steps"] * n["going"]
    for a in (n["a"][0] + 0.06, n["a"][1] - 0.06):
        ways = [(-0.02, n["top"]), (-n["deep"], n["top"]), (-n["deep"] - run, low)]
        pts = [(*line.at(a, d), z) for d, z in ways]
        out += steelwork.guard(pts, [0.5 * high, high], 1.6, "flashing", 0.02)
    return out


def _doors(n):
    """Pairs of plain steel leaves in their frames, shut, with a bar where they meet."""
    line, leaf, metal, e = Line(n["line"], n["toward"]), [], [], 0.05
    for a0, a1, z0, z1 in n["leaves"]:
        mid = (a0 + a1) / 2
        for a in ((a0, a0 + e), (a1 - e, a1)):
            leaf += masonry.block(line, a, (-0.06, 0.0), (z0, z1))
        leaf += masonry.block(line, (a0 + e, a1 - e), (-0.06, 0.0), (z1 - e, z1))
        for a in ((a0 + e + 0.004, mid - 0.004), (mid + 0.004, a1 - e - 0.004)):
            leaf += masonry.block(line, a, (-0.035, 0.0), (z0, z1 - e - 0.004))
        metal += masonry.block(line, (mid - 0.02, mid + 0.02), (-0.055, -0.03), (z0, z1 - e - 0.01))
        metal += masonry.block(line, (mid - 0.2, mid - 0.05), (-0.1, -0.03), (z0 + 0.95, z0 + 1.02))
    return [(n["what"], leaf), ("zinc", metal)]


def disc(line, at, radius, d, sides=14):
    """A flat round lid on a wall."""
    turn = [2 * math.pi * i / sides for i in range(sides)]
    rows = [
        [(*line.at(at[0] + radius * math.cos(t), y), at[1] + radius * math.sin(t)) for t in turn]
        for y in d
    ]
    return [
        rows[0],
        rows[1][::-1],
        *([rows[0][i], rows[0][i - 1], rows[1][i - 1], rows[1][i]] for i in range(sides)),
    ]


def machine(n):
    """An outdoor cooling unit: a pale case on two feet with round grilles, one over the other."""
    (s, u), (ds, du, high), z = n["at"], n["size"], n["foot"]
    ends = (s - ds / 2, s + ds / 2), (u - du / 2, u + du / 2)
    case = blocks.box(*ends, (z, z + high))
    east = n["face"] == "u"
    line, mid = (Line((0.0, ends[1][1]), 180), -s) if east else (Line((ends[0][1], 0.0), 90), u)
    dark, step = [], high / n["fans"]
    other = Line((ends[0][0], 0.0), 270)
    for i in range(n["fans"]):
        h = z + (i + 0.5) * step
        dark += disc(line, (mid, h), 0.4 * min(step, max(ds, du)), (-0.025, 0.0))
        if not east:  # the lane sees these from the north
            dark += disc(other, (-u, h), 0.4 * min(step, du), (-0.025, 0.0))
    feet = []
    for k in (-0.32, 0.32):
        a = (
            (ends[0], (u + k * du - 0.04, u + k * du + 0.04))
            if not east
            else ((s + k * ds - 0.04, s + k * ds + 0.04), ends[1])
        )
        feet += blocks.box(*a, (z - 0.3, z))
    return [("white", case), ("grille", dark), ("zinc", feet)]


def _meters(n):
    """Meter boxes on the block's north wall, each with its pipe up the wall."""
    (s, _), (z0, z1), boxes, pipes = n["line"], n["z"], [], []
    for u in n["u"]:
        boxes += blocks.box((s - n["deep"], s), (u - n["half"], u + n["half"]), (z0, z1))
        pipes.append(("zinc", 0.025, (s - 0.05, u, z1), (s - 0.05, u, n["pipe"])))
        pipes.append(("zinc", 0.025, (s - 0.05, u, z0), (s - 0.05, u, z0 - 0.9)))
    return [("machine", boxes)], pipes


def _floodlights(places):
    faces = []
    for s, u, z in places:
        faces += blocks.box((s - 0.05, s + 0.05), (u - 0.12, u - 0.02), (z, z + 0.16))
        faces += blocks.box((s - 0.24, s + 0.24), (u - 0.1, u + 0.26), (z + 0.16, z + 0.3))
    return [("lamp", faces)]


def _sheet(ring, thick):
    """A flat steel plate: its outline in space, `thick` toward the south."""
    turn = sum(p[1] * q[2] - q[1] * p[2] for p, q in zip(ring, [*ring[1:], ring[0]], strict=True))
    a = [tuple(p) for p in (ring[::-1] if turn > 0 else ring)]
    b = [(p[0] + thick, p[1], p[2]) for p in a]
    return [a, b[::-1], *([a[i], a[i - 1], b[i - 1], b[i]] for i in range(len(a)))]


def _figure(n):
    """A figure of wire on a mast: a skirt of bent wires with hoops round it, and its head."""
    (s, u), (z0, z1), rods, turn = n["at"], n["z"], [], math.tau / n["wires"]
    high = z1 - z0
    rods.append(("rust", 0.04, (s, u, z0), (s, u, z1)))

    def round_(r, z, i):
        return s + r * math.cos(i * turn), u + r * math.sin(i * turn), z

    shape = [(r, z0 + k * high) for r, k in n["shape"]]
    for i in range(n["wires"]):
        path = [round_(r, z, i + 0.45 * k) for k, (r, z) in enumerate(shape)]
        rods += steelwork.rods(path, "rust", 0.014)
        for (r, z), (q, y) in zip(shape, shape[1:], strict=False):
            rods += steelwork.rods([round_(r, z, i), round_(q, y, i + 1.5)], "rust", 0.01)
    return rods


def _art(n):
    """The students' steel works on the lawn: a red house of tubes, a figure of wire, one of blue
    plates and one of red plates."""
    h, red = n["house"], []
    for s in h["s"]:
        red += steelwork.rods([(s, u, z) for u, z in h["frame"]], "red", 0.04)
    for u, z in h["frame"][1:-1]:
        red += steelwork.rods([(s, u, z) for s in h["s"]], "red", 0.03)
    plates = [
        (what, [f for ring in n[what] for f in _sheet(ring, 0.02)]) for what in ("red", "blue")
    ]
    return [("_red_house_UNVERIFIED", [], red),
            ("_wire_figure_UNVERIFIED", [], _figure(n["figure"])),
            ("_steel_figures_UNVERIFIED", plates, [])]  # fmt: skip


def parts(plan):
    out = [(n["label"], front(n), []) for n in plan["fronts"]]
    for n in plan["strips"]:
        (z0, z1), o = n["z"], n["out"]
        path = [tuple(p) for p in n["path"]]
        ring = [(-0.05, z0), (o, z0), (o, z1), (-0.05, z1)]
        out.append((n["label"], [(n["what"], blocks.strip(path, ring))], []))
    c, stone = plan["columns"], []
    for key, what in (("stone", "base"), ("white", "white")):
        for at in c[key]["at"]:
            skin, caps = blocks.turned(at, [(c["radius"], z) for z in c[key]["z"]], 18)
            stone += [("round " + what, skin), (what, caps)]
    out.append(("_columns", stone, []))
    out += [(n["label"], _doors(n), []) for n in plan["doors"]]
    out += [
        (n["label"], steps(n, Line(n["line"], n["toward"])), _step_rails(n)) for n in plan["stairs"]
    ]
    out.append(("_boxes", [(n["what"], blocks.box(*n["at"])) for n in plan["boxes"]], []))
    out.append(("_cooling_units", [p for n in plan["machines"] for p in machine(n)], []))
    out.append(("_meters", *_meters(plan["meters"])))
    out.append(("_floodlights", _floodlights(plan["floodlights"]), []))
    for label, key, what in (
        ("_porch_rail", "rails", "flashing"),
        ("_roof_rails", "roof_rails", "gold"),
    ):
        rods = [r for p in plan[key] for r in steelwork.guard(p, [0.5, 1.0], 1.6, what, 0.02)]
        out.append((label, [], rods))
    out += _art(plan["art"])
    return out
