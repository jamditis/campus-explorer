"""The Kasser Theater's terrace as meshes: slab floor, stair, ramp in three runs, walls and rails.
What stands where is worked out in terrace.py from the measured numbers in footprint.json."""

import math

import bmesh
import kit
from details import bar, pipe

from . import terrace

# the three tones of the floor's slabs, dark to light: as light beside the white walls as in the
# drone photographs of 2020, 2023 and 2024
SLABS = ("#8d7e70", "#9c8c7c", "#a99888")


def _materials():
    m, c = kit.mat, kit.srgb
    return {
        "slab": [m("concrete", f"kasser_slab_{i}", c(v), 0.9) for i, v in enumerate(SLABS)],
        "groove": m("concrete", "kasser_slab_groove", c("#77746d"), 0.95),
        "lane": m("concrete", "kasser_lane", c("#b9b5ab"), 0.92),
        "stair": m("concrete", "kasser_steps", c("#e2dfd6"), 0.85),
        "wall": m("plaster", "kasser_wall", c("#e6dfd1"), 0.91),
        "coping": m("concrete", "kasser_coping", c("#d6d4d0"), 0.87),
        "red": m("metal", "kasser_maroon", c("#7a3c42"), 0.58, metal=0.27),
        "bronze": m("metal", "kasser_bronze", c("#2f2b28"), 0.5, metal=0.4),
        "lens": m("glass", "lamp_uplight", c("#d9d6cc"), 0.35),
        "shade": m("metal", "kasser_shade", c("#2a1712"), 0.9),
    }


def _box(b, at, s, u, z, material):
    """A block between two values each of s, u and z, without its underside."""
    v = [
        at(p, q, h) for h in z for p, q in ((s[0], u[0]), (s[1], u[0]), (s[1], u[1]), (s[0], u[1]))
    ]
    b.faces(v, [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], material)


def _floor(b, t, at, m):
    """The slabs and the joints between them as one surface: the outline cut along both edges of
    every joint, each piece in what it shows. Then the ramp's lanes and its west landing."""
    bm = bmesh.new()
    whole = bm.faces.new([bm.verts.new((s, u, 0)) for s, u in terrace.floor(t)])
    whole.normal_update()  # else the cut below does not know which side of the outline is inside
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    for lines in terrace.joints(t):
        for (s0, u0), (s1, u1) in lines:
            n = math.dist((s0, u0), (s1, u1))
            no = ((u0 - u1) / n, (s1 - s0) / n, 0)
            for side in (-terrace.JOINT, terrace.JOINT):
                co = (s0 + no[0] * side, u0 + no[1] * side, 0)
                everything = bm.verts[:] + bm.edges[:] + bm.faces[:]
                bmesh.ops.bisect_plane(bm, geom=everything, dist=1e-5, plane_co=co, plane_no=no)
    for f in bm.faces:
        c = f.calc_center_median()
        what = terrace.slab(t, c.x, c.y)
        ring = [at(v.co.x, v.co.y, terrace.floor_level(t, v.co.x)) for v in f.verts]
        b.faces(ring, [range(len(ring))], m["groove"] if what == "joint" else m["slab"][what])
    bm.free()
    for p in t["plates"]:
        (s0, z0), (s1, z1) = sorted(zip(p["s"], p["z"], strict=True))
        u0, u1 = p["u"]
        b.faces(
            [at(s0, u0, z0), at(s1, u0, z1), at(s1, u1, z1), at(s0, u1, z0)], [range(4)], m["lane"]
        )
    toe, under, (u0, u1) = t["plates"][0], t["stair"]["under"], t["plates"][0]["u"]
    s, z = toe["s"][0], toe["z"][0]
    b.faces([at(s, u0, under), at(s, u1, under), at(s, u1, z), at(s, u0, z)], [range(4)], m["lane"])


def _walls(b, t, at, m):
    for what, boxes in terrace.blocks(t).items():
        for s, u, z in boxes:
            _box(b, at, s, u, z, m[what])
    for s, u, z in terrace.copings(t):
        _box(b, at, s, u, z, m["coping"])
        under = [
            at(p, q, z[0]) for p, q in ((s[0], u[0]), (s[0], u[1]), (s[1], u[1]), (s[1], u[0]))
        ]
        b.faces(under, [range(4)], m["coping"])  # its lip shows from below


def _pipe(b, points, at, red):
    """A round pipe through points of the terrace's frame."""
    pipe(b, [at(*p) for p in points], red)


def _rails(b, t, at, turn, red):
    for r in terrace.rails(t):
        for p, q, thick in r["bars"]:
            if math.dist(p[:2], q[:2]) < 1e-6:  # an upright: square to the rail
                x, y, z = at(p[0], p[1], (p[2] + q[2]) / 2)
                b.box((x, y, z), (thick, thick, q[2] - p[2]), red, turn)
            elif thick == terrace.BAR:
                a, c = at(*p), at(*q)
                n = math.dist(a[:2], c[:2])
                bar(b, a, c, ((c[1] - a[1]) / n, (a[0] - c[0]) / n), thick, red)
            else:
                b.beam(at(*p), at(*q), thick, thick, red)
    for line in terrace.grips(t):
        _pipe(b, line, at, red)
    for h in terrace.handrails(t):
        _pipe(b, h["pipe"], at, red)
        for p, q in h["posts"]:
            _pipe(b, [p, q], at, red)


def _drum(b, x, y, z, r, material, sides=16):
    """A round body that stands upright, from z[0] to z[1]."""
    ring = [math.tau * i / sides for i in range(sides)]
    v = [(x + r * math.cos(a), y + r * math.sin(a), k) for k in z for a in ring]
    around = [(i, (i + 1) % sides, sides + (i + 1) % sides, sides + i) for i in range(sides)]
    b.faces(v, [*around, range(sides, 2 * sides), range(sides - 1, -1, -1)], material)


def _lights(b, t, at, turn, m):
    """The round lights let into the floor before the theatre, the lamps on the ramp's walls, which
    look south, and the lit bollards: a post, a bright ring and a wider cap."""
    for s, u in t["uplights"]:
        x, y, z = at(s, u, terrace.floor_level(t, s))
        _drum(b, x, y, (z - 0.02, z + 0.008), 0.15, m["bronze"])
        _drum(b, x, y, (z + 0.004, z + 0.014), 0.115, m["lens"])
    for s, u, z in t["sconces"]:
        b.box(at(s, u - 0.05, z), (0.28, 0.1, 0.16), m["bronze"], turn)
        b.box(at(s, u - 0.05, z - 0.084), (0.22, 0.07, 0.012), m["lens"], turn)
    p = t["bollards"]
    for s, u in p["at"]:
        x, y, z = at(s, u, terrace.floor_level(t, s))
        ring, cap, top = z + p["high"] - 0.06, z + p["high"] - 0.03, z + p["high"]
        _drum(b, x, y, (z - 0.02, ring + 0.005), p["wide"] / 2, m["bronze"])
        _drum(b, x, y, (ring, cap + 0.005), p["cap"] / 2 - 0.02, m["lens"])
        _drum(b, x, y, (cap, top), p["cap"] / 2, m["bronze"])


def _stair(b, t, at, m):
    for ring in terrace.stair(t):
        b.faces([at(*p) for p in ring], [range(len(ring))], m["stair"])


def build(plan, name):
    t, m, base = plan, _materials(), name.removesuffix("_UNVERIFIED")
    (dx, dy), at = t["frame"]["toward"], lambda s, u, z: (*terrace.place(plan, s, u), z)
    turn = math.degrees(math.atan2(dy, dx))
    made = []
    for part, fill in (
        ("_floor", lambda b: _floor(b, t, at, m)),
        ("_stair", lambda b: _stair(b, t, at, m)),
        ("_walls", lambda b: _walls(b, t, at, m)),
        ("_rails_UNVERIFIED", lambda b: _rails(b, t, at, turn, m["red"])),
        ("_lights", lambda b: _lights(b, t, at, turn, m)),
    ):
        builder = kit.Builder(base + part)
        fill(builder)
        obj = builder.finish(recalc=part.startswith("_rails"))
        obj["tile"] = "kasseraccess"
        made.append(obj)
    return made
