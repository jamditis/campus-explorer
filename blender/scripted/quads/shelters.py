"""Light roofs that the quads have: the white trellis before the School of Business, the small round
shelter by the woods west of the amphitheatre, and awnings over doors. The shapes are pure geometry
(tests/py/test_shelters.py); `build_trellis`, `build_round` and `build_awning` write them."""

import math

try:
    import kit
except ImportError:  # outside Blender: the tests use the pure part
    kit = None

SLAT, PITCH = 0.09, 0.21  # a slat's width, and the step from one to the next
TWIN, GIRDER = 0.24, 0.16  # how far a pair of girders stands from the column's middle; its width
EDGE = 0.12  # width of the beam along the front


def trellis(plan):
    """A trellis in its own frame: u along `line` (the row of columns), v to its left, z NAVD88.
    `line` runs from the roof's one end to the other; `columns` are their places along it in
    metres; `front` and `back` are the roof's reach to the right and the left of the row. On each
    column lies a pair of girders from front to back; panels of slats lie on them and end over
    them. Returns the boxes (u0, u1, v0, v1, z0, z1) by kind, and the long parts of the front and
    the back (u0, u1, v0, v1, z0, z1, cut), whose lower edge is `cut` shorter at each end."""
    (x0, y0), (x1, y1) = plan["line"]
    n, front, back = math.hypot(x1 - x0, y1 - y0), plan["front"], plan["back"]
    foot, stone, beam, rest, top = (plan[k] for k in ("foot", "stone", "beam", "rest", "top"))
    if not foot < stone < beam < rest < top:
        raise ValueError(f"{plan['name']}: foot, stone, beam, rest and top rise in this order")
    a, columns = plan["size"] / 2, sorted(plan["columns"])
    if columns[0] < a or columns[-1] > n - a:
        raise ValueError(f"{plan['name']}: a column stands outside the roof")
    out = {"stone": [], "shafts": [], "girders": [], "slats": [], "plates": []}
    for u in columns:
        for r, z0, z1 in ((a + 0.06, foot - 0.1, stone - 0.08), (a + 0.11, stone - 0.08, stone)):
            out["stone"].append((u - r, u + r, -r, r, z0, z1))
        for r, z0, z1 in (
            (a + 0.03, stone, stone + 0.1),
            (a, stone + 0.1, beam - 0.12),
            (a + 0.1, beam - 0.12, beam),
        ):
            out["shafts"].append((u - r, u + r, -r, r, z0, z1))
        out["plates"].append((u - 0.07, u + 0.07, -a - 0.03, -a, stone + 0.7, stone + 1.5))
        for s in (-TWIN, TWIN):
            mid = u + s
            out["girders"].append(
                (mid - GIRDER / 2, mid + GIRDER / 2, -front + EDGE, back - EDGE, beam, rest)
            )
    ends = [0.0, *(u + s for u in columns for s in (-TWIN, TWIN)), n]
    count = round((front + back - SLAT) / PITCH)
    for k in range(count + 1):
        v = -front + (front + back - SLAT) * k / count
        for u0, u1 in zip(ends[::2], ends[1::2], strict=True):
            out["slats"].append((u0, u1, v, v + SLAT, rest, top))
    long = [
        (0.0, n, -front, -front + EDGE, beam, rest, plan["cut"]),
        (0.0, n, back - EDGE, back, beam, rest, plan["cut"]),
    ]
    return out, long


def bell(plan, sides=24, thick=0.05):
    """The round shelter's roof: a thin shell on the rings (radius, z) of the plan's `profile`, from
    its edge to its top, hollow like a bell, as the scan has it. Points and faces, wound outward."""
    rings = [tuple(p) for p in plan["profile"]]
    if any(b[0] >= a[0] or b[1] <= a[1] for a, b in zip(rings, rings[1:], strict=False)):
        raise ValueError(f"{plan['name']}: the profile goes inward and up, ring by ring")
    turn = [2 * math.pi * k / sides for k in range(sides)]
    x, y = plan["at"]
    skins = [(r, z - thick) for r, z in rings[::-1]] + rings  # up the inside of it, down no side
    verts = [(x + r * math.cos(a), y + r * math.sin(a), z) for r, z in skins for a in turn]
    faces, n = [], len(skins)
    for i in range(n - 1):
        for k in range(sides):
            a, b = i * sides + k, i * sides + (k + 1) % sides
            faces.append((a, b, b + sides, a + sides))
    faces.append(tuple(range(sides))[::-1])
    faces.append(tuple(range((n - 1) * sides, n * sides)))
    return verts, faces


def awning(plan):
    """An awning on a wall: `wall` its line there, left to right as one faces the wall from outside;
    `depth` how far it stands out; `high` its level at the wall, `edge` along its front; `valance`
    the height of the cloth that hangs from the edge. With `"arched": true` it is highest in the
    middle and falls to both ends. One skin: points, and faces that look up and outward."""
    (x0, y0), (x1, y1) = plan["wall"]
    n, edge, rise = math.hypot(x1 - x0, y1 - y0), plan["edge"], plan["high"] - plan["edge"]
    if rise <= 0 or n < 0.5:
        raise ValueError(f"{plan['name']}: the wall side is the higher one")
    ux, uy = (x1 - x0) / n, (y1 - y0) / n
    count = 8 if plan.get("arched") else 1
    f = [i / count for i in range(count + 1)]
    lift = [math.sin(math.pi * k) ** 0.8 if plan.get("arched") else 1.0 for k in f]

    def at(k, out, z):  # right of the wall's line: outside
        return (x0 + ux * n * k + uy * out, y0 + uy * n * k - ux * out, z)

    back = [at(k, 0.0, edge + rise * a) for k, a in zip(f, lift, strict=True)]
    front = [at(k, plan["depth"], edge) for k in f]
    low = [at(k, plan["depth"], edge - plan["valance"]) for k in f]
    m, faces = count + 1, []
    for i in range(count):
        faces.append((m + i, m + i + 1, i + 1, i))  # the slope
        faces.append((2 * m + i, 2 * m + i + 1, m + i + 1, m + i))  # the valance
    verts = [*back, *front, *low]
    for i, way in ((0, 1), (count, -1)):  # the ends: the cloth's side, and its valance
        k = len(verts)
        verts += [at(f[i], 0.0, edge - plan["valance"]), at(f[i], 0.0, edge)]
        for face in ((k, 2 * m + i, m + i, k + 1), (k + 1, m + i, i)):
            faces.append(face[::way])
    faces = [q for q in faces if len({verts[i] for i in q}) == len(q)]
    return verts, faces


def build_trellis(plan, name):
    white = kit.mat("paint", "trellis_white", kit.srgb(plan.get("colour", "#f1ede8")), 0.6)
    stone = kit.mat("concrete", "trellis_foot", kit.srgb(plan.get("stone_colour", "#cfc0a8")), 0.9)
    grey = kit.mat("metal", "trellis_plate", kit.srgb("#5d5a58"), 0.6, 0.4)
    kinds = {"stone": stone, "plates": grey}
    (x0, y0), (x1, y1) = plan["line"]
    turn = math.degrees(math.atan2(y1 - y0, x1 - x0))
    b, P = kit.Builder(name), kit.placer((x0, y0, 0.0), turn)
    boxes, long = trellis(plan)
    for kind, items in boxes.items():
        for u0, u1, v0, v1, z0, z1 in items:
            mid = P((u0 + u1) / 2, (v0 + v1) / 2, (z0 + z1) / 2)
            b.box(mid, (u1 - u0, v1 - v0, z1 - z0), kinds.get(kind, white), angle=turn)
    for u0, u1, v0, v1, z0, z1, cut in long:
        ring = [(u0 + cut, z0), (u1 - cut, z0), (u1, z1), (u0, z1)]
        verts = [P(u, v, z) for v in (v0, v1) for u, z in ring]
        faces = [(0, 1, 2, 3), (7, 6, 5, 4)]
        faces += [(i, i + 4, (i + 1) % 4 + 4, (i + 1) % 4) for i in range(4)]
        b.faces(verts, faces, white)
    return [b.finish(weld=0.0)]


def build_round(plan, name):
    roof = kit.mat("metal", "round_shelter", kit.srgb(plan.get("colour", "#3b3a38")), 0.6, 0.3)
    pale = kit.mat("paint", "round_shelter_finial", kit.srgb("#e8e4da"), 0.6)
    b, (x, y) = kit.Builder(name), plan["at"]
    b.faces(*bell(plan), roof)
    (r, edge), peak = plan["profile"][0], plan["profile"][-1][1]
    for k in range(plan["posts"]):
        a = 2 * math.pi * (k + 0.5) / plan["posts"]
        px, py = x + 0.8 * r * math.cos(a), y + 0.8 * r * math.sin(a)
        b.tube((px, py, plan["foot"] - 0.1), (px, py, edge + 0.05), 0.045, roof, sides=8)
    b.tube((x, y, peak - 0.05), (x, y, peak + 0.25), 0.06, pale, sides=8, radius1=0.02)
    return [b.finish(weld=0.0, recalc=False)]


def build_awning(plan, name):
    cloth = kit.mat("paint", "awning_" + plan["colour"][1:], kit.srgb(plan["colour"]), 0.85)
    b = kit.Builder(name)
    b.faces(*awning(plan), cloth)
    for x, y in plan.get("posts", ()):
        b.tube((x, y, plan["foot"] - 0.1), (x, y, plan["edge"]), 0.035, cloth, sides=6)
    return [b.finish(weld=0.0, recalc=False)]
