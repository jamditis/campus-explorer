"""The plants that a look names at its building, each where somebody saw it:

"plants": [{"kind": "ball", "at": 0.2, "out": 0.9, "high": 0.8},
           {"kind": "low", "side": "left", "at": 0.1, "to": 0.9, "n": 5},
           {"kind": "BlueSpruce", "at": 1.2, "out": 4.5, "high": 7.0}]

`kind`: a word of KIT, or a tree of the viewer by its name. `side`: front, left, right or back, as
in the rest of a look. `at`: the share of that side from its left end, seen from outside; less than
0 or more than 1 is beside the building. `to` and `n`: a row of n plants from `at` to `to`. `out`:
metres from the wall there, or from the porch before it, to the plant's middle. `high`: its height
in metres. `tint`: the flowers of a hydrangea.
"""

import math

KIT = {  # word: (the kit's prop, how high that is, how far its leaves reach, metres)
    "ball": ("shrub_round", 0.9, 0.56),
    "low": ("shrub_low", 0.6, 0.65),
    "shrub": ("shrub_tall", 1.7, 0.5),
    "cone": ("arborvitae", 3.6, 0.56),
    "hydrangea": ("hydrangea", 1.0, 0.6),
}
OVER = 0.15  # metres that leaves may hang over a walk
FOOT = 0.06  # metres between leaves and a wall: its foundation stands out a little
TREES = {  # name: (its usual height, its crown's radius as a share of the height)
    "BlueSpruce": (7.0, 0.26), "NorwaySpruce": (12.0, 0.32), "WhitePine": (12.0, 0.3),
    "Cherry": (5.0, 0.42), "RedMaple": (8.0, 0.36), "SugarMaple": (9.0, 0.36),
    "HoneyLocust": (9.0, 0.36), "PinOak": (11.0, 0.32), "LondonPlane": (12.0, 0.34),
}  # fmt: skip
WORDS = {"kind", "side", "at", "to", "n", "out", "high", "tint"}
TURN = {"front": 0, "right": 1, "back": 2, "left": 3}  # quarter turns against the clock from above


def check(name, rows):
    for r in rows:
        if set(r) - WORDS or r.get("side", "front") not in TURN:
            raise ValueError(f"{name}: `plants` cannot read {r}")
        if r.get("kind") not in KIT and r.get("kind") not in TREES:
            raise ValueError(f"{name}: no plant {r.get('kind')!r}: {', '.join([*KIT, *TREES])}")


def porch(row, porches, s, long):
    """How deep the porch is that stands before the place `s` of a wall `long` metres long."""
    deep = [0.0]
    for q in porches:
        stoop = q["kind"] == "stoop"
        wide = q.get("wide", 1.7 if stoop else long) / 2 + 0.3
        if q.get("side", "front") == row.get("side", "front"):
            if abs(s - q.get("at", 0.5) * long) < wide:
                deep.append(q.get("deep", 1.2 if stoop else 2.1))
    return max(deep)


def spots(ring, way, row, porches=()):
    """Where the plants of a row stand by the outline `ring` of a building, its front to `way`."""
    from shapely.geometry import LineString, Point, Polygon  # only here: looks.py is without it

    n = way
    for _ in range(TURN[row.get("side", "front")]):
        n = (-n[1], n[0])
    u = (-n[1], n[0])  # to the right, seen from outside
    along = [x * u[0] + y * u[1] for x, y in ring]
    lo, hi = min(along), max(along)
    far = max(x * n[0] + y * n[1] for x, y in ring) + 1
    body, many = Polygon(ring).buffer(0), row.get("n", 1)
    a, b = row.get("at", 0.5), row.get("to", row.get("at", 0.5))
    for k in range(many):
        s = lo + (hi - lo) * (a + (b - a) * (k / (many - 1) if many > 1 else 0))
        inside = min(max(s, lo + 0.05), hi - 0.05)  # beside the building: from its nearest wall
        ray = LineString([(u[0] * inside + n[0] * f, u[1] * inside + n[1] * f)
                          for f in (far, far - 200)])  # fmt: skip
        d = far - Point(ray.coords[0]).distance(body.intersection(ray)) + row.get("out", 0.9)
        d += porch(row, porches, s - lo, hi - lo)
        yield u[0] * s + n[0] * d, u[1] * s + n[1] * d


def off_the_paving(q, way, row, hard, room=0.6, wall=1.5):
    """The spot of a tree, or the first one nearer to the wall whose trunk stands clear of streets
    and walks (`hard`); None if there is none. For a bush `room` is the metres from its middle to
    the paving and `wall` those to the wall."""
    from shapely.geometry import Point

    n = way
    for _ in range(TURN[row.get("side", "front")]):
        n = (-n[1], n[0])
    far = max(row.get("out", 0.9) - wall, 0)
    for k in range(math.ceil(far / 0.25) + 1):
        nearer = min(k * 0.25, far)
        spot = q[0] - n[0] * nearer, q[1] - n[1] * nearer
        if all(g.distance(Point(spot)) > room for g in hard):
            return spot
    return None


def bed(q, way, row, hard, wide):
    """(spot, size) of a bush whose leaves reach `wide` metres: where the look has it, else nearer
    to the wall, else a smaller one. None where there is only paving."""
    for size in (1.0, 0.85, 0.7, 0.55):
        reach = wide * size
        if spot := off_the_paving(q, way, row, hard, max(reach - OVER, 0.1), reach + FOOT):
            return spot, size
    return None


def place(p, x, rows, ring, way, porches=()):
    """The plants of one look: bushes into the props `x`, trees into the plan's list."""
    count, hard = 0, [g for k, g in p.laid.items() if k != "lawn"]
    for row in rows:
        for q in spots(ring, way, row, porches):
            kind = row["kind"]
            lot = (q[0] * 7.3 + q[1] * 3.1) % 1  # each its own turn and size
            if kind in KIT:
                prop, tall, wide = KIT[kind]
                size = row.get("high", tall) / tall * (0.94 + 0.12 * lot)
                if (found := bed(q, way, row, hard, wide * size)) is None:
                    print(f"no bed for a {kind} of a look at {q[0]:.0f}, {q[1]:.0f}")
                    continue
                q, size = found[0], size * found[1]
                x.grow(prop, *q, p.z(*q) - 0.03, lot * math.tau, size, row.get("tint", -1))
                x.hold(*q, 0.4)
            elif (q := off_the_paving(q, way, row, hard)) is None:
                print(f"no lawn for a {kind} of a look at {ring[0][0]:.0f}, {ring[0][1]:.0f}")
                continue
            else:
                tall, wide = TREES[kind]
                high, kinds = row.get("high", tall), p.d["kinds"]
                if kind not in kinds:
                    kinds.append(kind)
                stands = [t for t in p.d["trees"] if math.dist(t[:2], q) > 1.5]
                p.d["trees"] = [*stands, [*q, high, high * wide, kinds.index(kind)]]
            count += 1
    return count
