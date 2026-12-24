"""Parts that the ground round the Student Center has and no other builder makes: the white parapets
of its sunken walks (a deep beam on stub posts over a low wall), the picnic tables on its east lawn
and the low sloping roof north of the Annex. The shapes are pure geometry
(tests/py/test_studentcourt.py); `build_parapet`, `build_tables` and `build_roof` write them."""

import math

import geom

try:
    import kit
except ImportError:  # outside Blender: the tests use the pure part
    kit = None

BEAM, GAP = 0.45, 0.23  # height of the beam, and of the slot between it and the wall under it


def bar(path, low, high, thick):
    """A solid bar along `path` ([x, y] points): its under side at `low`, its top at `high` (one
    level per point), `thick` wide. Points and faces, wound outward."""
    left, right = geom.offset(path, thick / 2), geom.offset(path, -thick / 2)
    n, verts = len(path), []
    for side in (left, right):
        for levels in (low, high):
            verts += [(p[0], p[1], z) for p, z in zip(side, levels, strict=True)]
    lb, lt, rb, rt = 0, n, 2 * n, 3 * n
    faces = [(lb, rb, rt, lt), (rb + n - 1, lb + n - 1, lt + n - 1, rt + n - 1)]
    for i in range(n - 1):
        j = i + 1
        faces += [
            (lb + j, lb + i, lt + i, lt + j),
            (rb + i, rb + j, rt + j, rt + i),
            (lt + i, rt + i, rt + j, lt + j),
            (lb + i, lb + j, rb + j, rb + i),
        ]
    return verts, faces


def parapet(plan):
    """The two bars of a parapet and the places of its posts. `crest` holds [x, y, z] with z the top
    of the beam; `foot` is the level the wall under it starts from (one, or several spread along the
    path); `every` the distance between the posts. Returns the wall, the beam and the posts
    [x, y, bottom, top, angle]."""
    line = [p[:2] for p in plan["crest"]]
    top = [p[2] for p in plan["crest"]]
    under = [z - plan.get("beam", BEAM) for z in top]
    sill = [z - plan.get("gap", GAP) for z in under]
    foot = geom.graded(line, plan["foot"])
    if any(f >= c for f, c in zip(foot, sill, strict=True)):
        raise ValueError(f"{plan['name']}: the wall's foot lies over its top")
    posts, first = [], True
    runs = zip(plan["crest"], plan["crest"][1:], strict=False)
    for i, (a, b) in enumerate(runs):
        n = math.hypot(b[0] - a[0], b[1] - a[1])
        count = max(1, round(n / plan["every"]))
        for k in range(0 if first else 1, count + 1):
            t = min(max(k / count, 0.12 / n), 1 - 0.12 / n)
            low, high = (v[i] + (v[i + 1] - v[i]) * t for v in (sill, under))
            turn = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
            x, y = (a[j] + (b[j] - a[j]) * t for j in (0, 1))
            posts.append((x, y, low - 0.05, high + 0.05, turn))
        first = False
    return bar(line, foot, sill, plan["wall"]), bar(line, under, top, plan["thick"]), posts


def table():
    """A picnic table of planks on two solid legs, u along it and v across, z from the ground: its
    boxes (u0, u1, v0, v1, z0, z1) by material."""
    wood = [(-0.95, 0.95, -0.36 + 0.185 * k, -0.19 + 0.185 * k, 0.7, 0.75) for k in range(4)]
    for s in (-1, 1):
        for a in (0.56, 0.71):
            v = sorted((s * a, s * (a + 0.14)))
            wood.append((-0.95, 0.95, *v, 0.41, 0.46))
    stone = []
    for u in (-0.62, 0.62):
        stone.append((u - 0.06, u + 0.06, -0.24, 0.24, -0.05, 0.7))
        stone.append((u - 0.06, u + 0.06, -0.33, 0.33, 0.6, 0.7))
        stone.append((u - 0.055, u + 0.055, -0.8, 0.8, 0.1, 0.24))
        for s in (-1, 1):
            v = sorted((s * 0.62, s * 0.8))
            stone.append((u - 0.06, u + 0.06, *v, -0.05, 0.41))
    return {"wood": wood, "stone": stone}


def roof(plan):
    """A low solid with a sloping top: `corners` holds [x, y, z] anticlockwise, z the top's level;
    `foot` its bottom. Points and faces, wound outward."""
    ring, n = plan["corners"], len(plan["corners"])
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1], strict=True)) <= 0:
        raise ValueError(f"{plan['name']}: the corners run clockwise")
    verts = [(x, y, plan["foot"]) for x, y, _ in ring] + [tuple(p) for p in ring]
    faces = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    return verts, [*faces, tuple(range(n, 2 * n))]


def build_parapet(plan, name):
    white = kit.mat("concrete", "court_parapet", kit.srgb(plan.get("colour", "#d9d6cc")), 0.8)
    low, beam, posts = parapet(plan)
    b = kit.Builder(name)
    b.faces(*low, white)
    b.faces(*beam, white)
    for x, y, z0, z1, turn in posts:
        b.box((x, y, (z0 + z1) / 2), (0.16, plan["thick"] * 0.7, z1 - z0), white, angle=turn)
    return [b.finish(weld=0.0, recalc=False)]


def build_tables(plan, name):
    top, legs = plan.get("colour", "#a5876a"), plan.get("legs", "#6d6660")
    kinds = {
        "wood": kit.mat("wood", f"picnic_plank_{top[1:]}", kit.srgb(top), 0.8),
        "stone": kit.mat("concrete", f"picnic_leg_{legs[1:]}", kit.srgb(legs), 0.9),
    }
    b = kit.Builder(name)
    for x, y, z, turn in plan["at"]:
        place = kit.placer((x, y, z), turn)
        for kind, boxes in table().items():
            for u0, u1, v0, v1, z0, z1 in boxes:
                mid = place((u0 + u1) / 2, (v0 + v1) / 2, (z0 + z1) / 2)
                b.box(mid, (u1 - u0, v1 - v0, z1 - z0), kinds[kind], angle=turn)
    return [b.finish(weld=0.0)]


def build_roof(plan, name):
    white = kit.mat("concrete", "low_roof", kit.srgb(plan.get("colour", "#e4e2dc")), 0.7)
    b = kit.Builder(name)
    b.faces(*roof(plan), white)
    return [b.finish(weld=0.0, recalc=False)]
