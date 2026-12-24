"""What the yard round the Great Notch Yard House needs and no other builder makes: the joints
between the panels of its retaining wall (`panel_joints`) and the arched fabric shed at the foot of
the wall (`arched_shed`). Pure geometry, tested in tests/py/test_yardhouseground.py; `build` and
`build_shed` write it. Sizes come from the 2017 scan and the drone photograph of 2016."""

import math

try:
    import kit
except ImportError:  # outside Blender: the tests use the pure part
    kit = None

PROUD = 0.012  # how far a joint stands off the panels, so that it does not flicker


def joints(plan):
    """Thin quads on the wall's face, (points, seen from the outside). `at`: upright joints
    [x, y, way, low, high], `way` the bearing in degrees the face looks to; `courses`: level joints
    {"line": [[x, y], ...], "z"}, the face on the right of the line."""
    half, out = plan.get("width", 0.04) / 2, []
    for x, y, way, low, high in plan["at"]:
        c, s = math.cos(math.radians(way)), math.sin(math.radians(way))
        x, y = x + c * PROUD, y + s * PROUD
        a, b = (x + s * half, y - c * half), (x - s * half, y + c * half)
        out.append([(*a, low), (*b, low), (*b, high), (*a, high)])
    for course in plan.get("courses", ()):
        z = course["z"]
        for (x0, y0), (x1, y1) in zip(course["line"], course["line"][1:], strict=False):
            n = math.hypot(x1 - x0, y1 - y0)
            u, v = (y1 - y0) / n * PROUD, (x0 - x1) / n * PROUD
            a, b = (x0 + u, y0 + v), (x1 + u, y1 + v)
            out.append([(*a, z - half), (*b, z - half), (*b, z + half), (*a, z + half)])
    return out


def arch(width, height, n=20):
    """The half ellipse of the shed's cross section, from its right foot over the top."""
    turn = [math.pi * i / n for i in range(n + 1)]
    return [(width / 2 * math.cos(t), max(0.0, height * math.sin(t))) for t in turn]


def shed(plan):
    """{part: faces} of the shed in its own frame: u along it to its front, v to the left, z up."""
    long, width, height = plan["size"]
    rim, proud, h = plan.get("rim", 0.9), 0.05, long / 2
    out = {"cloth": [], "rim": [], "back": [], "door": []}

    def skin(part, u0, u1, line):
        for (v0, z0), (v1, z1) in zip(line, line[1:], strict=False):
            out[part].append([(u0, v0, z0), (u1, v0, z0), (u1, v1, z1), (u0, v1, z1)])

    inner, outer = arch(width, height), arch(width + 2 * proud, height + proud)
    skin("cloth", -h + rim, h - rim, inner)
    for u0, u1 in ((-h, -h + rim), (h - rim, h)):
        skin("rim", u0, u1, outer)
        for u, way in ((u0, -1), (u1, 1)):  # the thin edge where a rim ends
            for a, b, c, d in zip(inner, inner[1:], outer, outer[1:], strict=False):
                face = [(u, *a), (u, *c), (u, *d), (u, *b)]
                out["rim"].append(face if way > 0 else face[::-1])
    out["cloth"].append([(h - 0.02, v, z) for v, z in inner])
    out["back"].append([(-h + 0.02, v, z) for v, z in inner[::-1]])
    v, wide, tall = plan["door"]
    lo, hi = v - wide / 2, v + wide / 2
    out["door"].append([(h, lo, 0.05), (h, hi, 0.05), (h, hi, tall), (h, lo, tall)])
    return out


def build(plan, name):
    b = kit.Builder(name)
    dark = kit.mat("concrete", f"joint_{plan['colour'][1:]}", kit.srgb(plan["colour"]), 0.95)
    for quad in joints(plan):
        b.faces(quad, [(0, 1, 2, 3)], dark)
    return [b.finish(weld=0.0, recalc=False)]


def build_shed(plan, name):
    b, place = kit.Builder(name), kit.placer(plan["at"], plan["angle"])
    for part, faces in shed(plan).items():
        colour = plan["colours"][part]
        paint = kit.mat("metal", f"fabric_{colour[1:]}", kit.srgb(colour), 0.8)
        for ring in faces:
            b.faces([place(*p) for p in ring], [tuple(range(len(ring)))], paint)
    return [b.finish(weld=0.0, recalc=False)]
