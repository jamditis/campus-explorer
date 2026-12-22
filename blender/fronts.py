"""Shared parts for rebuilt building fronts: walls, windows, bands, eaves, doors. Runs in Blender.

One Build is one mesh object. A Frame is a wall plane: u runs to the right as seen from outside, v
is the height in metres above the frame's origin, d is the depth out of the wall (negative: into
the building). Every shape is a list of (u, v), anticlockwise as seen from outside. Coordinates are
world coordinates; the object stays at the origin.

    b = Build("Feliciano east front")
    F = Frame((x, y, z), (nx, ny))  # a point on the wall at u=0 v=0, and the outward direction
    w = Wall(b, F, rect(0, 0, 40, 20))  # any outline, also a curved gable: gable_outline(...)
    w.window(arch(4, 1, 5, 1.2), cols=4, rows=4)  # hole, reveal, glass, frame and bars
    w.group(12, 8, n=3, w=1.4, h=2.4, gap=0.6)  # 3 windows with one sill
    w.build()  # cuts the wall once, with every hole in it
    band(b, F, 0, 40, 15, CORNICE)
    eave(b, F, 0, 40, 19, out=1.6)
    downpipe(b, F, 20, 0, 19)
    b.finish(collection)

A 2x4 window is about 50 triangles with reveal and border, an arch of 14 segments with 4x4 bars
about 120.
"""

import math

import bpy
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

MATS = dict(
    wall="North_Feliciano_stucco_white",
    frame="North_Feliciano_frame_maroon",
    glass="North_Feliciano_glass_dark",
    sill="North_Feliciano_sill_tan",
    stone="North_Feliciano_caststone_base",
    tile="MSU_roof_tile_plain_red",
    trim="North_Feliciano_stucco_white",
    wood="North_Feliciano_frame_maroon",
)


# ---------------------------------------------------------------- shapes
def rect(u, v, w, h):
    return [(u, v), (u + w, v), (u + w, v + h), (u, v + h)]


def arch(u, v, w, spring, rise=None, n=14):
    """Round-headed opening: straight sides `spring` high, then a half ellipse (a half circle
    unless rise is given)."""
    r = w / 2
    k = r if rise is None else rise
    top = [
        (u + r + r * math.cos(math.pi * i / n), v + spring + k * math.sin(math.pi * i / n))
        for i in range(n + 1)
    ]
    return ([(u, v), (u + w, v)] if spring > 1e-6 else []) + top


def disc(uc, vc, r, n=16):
    return [
        (uc + r * math.cos(2 * math.pi * i / n), vc + r * math.sin(2 * math.pi * i / n))
        for i in range(n)
    ]


def quatrefoil(uc, vc, r, n=6):
    """Four lobes of radius r/2 around a square: the Mission medallion window."""
    a = r / 2
    out = []
    for k in range(4):
        t = k * math.pi / 2
        cx, cy = uc + a * math.cos(t), vc + a * math.sin(t)
        out += [
            (
                cx + a * math.cos(t - math.pi / 2 + math.pi * i / n),
                cy + a * math.sin(t - math.pi / 2 + math.pi * i / n),
            )
            for i in range(n)
        ]
    return out


def gable_outline(u0, u1, v0, shoulder, top, crown=0.45, step=0.12, n=12):
    """Curved Mission gable: flat shoulders at `shoulder`, a round crown to `top` over the middle
    `crown` part, a small
    reverse curve at each foot. Returns the whole outline from v0 up."""
    uc, half = (u0 + u1) / 2, (u1 - u0) / 2
    c = half * crown
    s = half * step
    h = top - shoulder
    foot = h * 0.3
    pts = [(u0, v0), (u1, v0), (u1, shoulder), (uc + c + s, shoulder)]
    pts += [
        (uc + c + s - s * math.sin(a), shoulder + foot * (1 - math.cos(a)))
        for a in [math.pi / 2 * i / 4 for i in range(1, 5)]
    ]
    pts += [
        (
            uc + c * math.cos(math.pi * i / n),
            shoulder + foot + (h - foot) * math.sin(math.pi * i / n),
        )
        for i in range(1, n)
    ]
    pts += [
        (uc - c - s + s * math.sin(a), shoulder + foot * (1 - math.cos(a)))
        for a in [math.pi / 2 * i / 4 for i in range(4, 0, -1)]
    ]
    pts += [(uc - c - s, shoulder), (u0, shoulder)]
    return pts


def inset(poly, t):
    """Offset an outline inward by t (mitred); good for convex shapes and soft curves."""
    n = len(poly)
    out = []
    for i in range(n):
        p, q, r = Vector(poly[i - 1]), Vector(poly[i]), Vector(poly[(i + 1) % n])
        a, b = (q - p), (r - q)
        if a.length < 1e-6 or b.length < 1e-6:
            a = b = a if a.length > b.length else b
        a, b = a.normalized(), b.normalized()
        na, nb = Vector((-a.y, a.x)), Vector((-b.y, b.x))
        m = na + nb
        k = max(m.dot(na), 0.35)
        out.append(tuple(q + m * (t / k)))
    return out


def span_v(poly, u):
    """Lowest and highest v of a shape on the vertical line u."""
    vs = []
    for (a, b), (c, d) in zip(poly, poly[1:] + poly[:1], strict=False):
        if min(a, c) <= u <= max(a, c) and abs(a - c) > 1e-9:
            vs.append(b + (d - b) * (u - a) / (c - a))
    return (min(vs), max(vs)) if vs else None


def span_u(poly, v):
    s = span_v([(b, a) for a, b in poly], v)
    return s


# ---------------------------------------------------------------- frame and mesh
class Frame:
    def __init__(self, origin, out):
        self.o = Vector(origin)
        self.n = Vector((out[0], out[1], 0)).normalized()
        self.r = Vector((-self.n.y, self.n.x, 0))

    def p(self, u, v, d=0.0):
        return self.o + self.r * u + self.n * d + Vector((0, 0, v))

    def moved(self, u=0, v=0, d=0):
        return Frame(self.p(u, v, d), self.n)

    def side(self, u, right=True, d=0.0):
        """The return wall at u. right=True: it faces right and its u=0 is this wall's corner,
        growing INTO the
        building. right=False: it faces left; its u=0 is this wall's corner and u is NEGATIVE into
        the building."""
        return Frame(self.p(u, 0, d), self.r if right else -self.r)


class Build:
    def __init__(self, name, mats=None):
        self.name, self.v, self.f, self.m, self.uv = name, [], [], [], []
        self.mats = dict(MATS, **(mats or {}))
        self.slots = []

    def face(self, pts, mat):
        """pts in world space, anticlockwise from outside; mat is a key of MATS or a material
        name."""
        name = self.mats.get(mat, mat)
        if name not in self.slots:
            self.slots.append(name)
        i = len(self.v)
        self.v += [tuple(p) for p in pts]
        self.f.append(tuple(range(i, i + len(pts))))
        self.m.append(self.slots.index(name))

    def poly(self, F, loops, mat, d=0.0):
        """A flat piece on a frame: loops[0] the outline, the rest holes."""
        flat = [q for L in loops for q in L]
        for t in tessellate_polygon([[Vector((a, b, 0)) for a, b in L] for L in loops]):
            a, b, c = (flat[k] for k in t)
            ar = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
            if abs(ar) < 1e-7:
                continue
            q = (a, b, c) if ar > 0 else (a, c, b)
            self.face([F.p(*k, d) for k in q], mat)

    def quad(self, F, u0, u1, v0, v1, d, mat):
        self.face([F.p(u0, v0, d), F.p(u1, v0, d), F.p(u1, v1, d), F.p(u0, v1, d)], mat)

    def edge(self, F, loop, d0, d1, mat, closed=True, inward=False):
        """Side faces along an outline between depths d0 (back) and d1 (front). inward: faces
        look into the shape."""
        n = len(loop)
        for i in range(n if closed else n - 1):
            a, b = loop[i], loop[(i + 1) % n]
            q = [F.p(*a, d1), F.p(*a, d0), F.p(*b, d0), F.p(*b, d1)]
            self.face(q[::-1] if inward else q, mat)

    def box(self, F, u0, u1, v0, v1, d0, d1, mat, skip=""):
        """A box on a frame. skip: any of b(ack) f(ront) l(eft) r(ight) t(op) d(own)."""
        P = F.p
        s = dict(
            f=[(u0, v0, d1), (u1, v0, d1), (u1, v1, d1), (u0, v1, d1)],
            b=[(u1, v0, d0), (u0, v0, d0), (u0, v1, d0), (u1, v1, d0)],
            l=[(u0, v0, d0), (u0, v0, d1), (u0, v1, d1), (u0, v1, d0)],
            r=[(u1, v0, d1), (u1, v0, d0), (u1, v1, d0), (u1, v1, d1)],
            t=[(u0, v1, d1), (u1, v1, d1), (u1, v1, d0), (u0, v1, d0)],
            d=[(u0, v0, d0), (u1, v0, d0), (u1, v0, d1), (u0, v0, d1)],
        )
        for k, q in s.items():
            if k not in skip:
                self.face([P(*c) for c in q], mat)

    def tris(self):
        return sum(len(f) - 2 for f in self.f)

    def finish(self, collection):
        me = bpy.data.meshes.new(self.name)
        me.from_pydata(self.v, [], self.f)
        for s in self.slots:
            if s not in bpy.data.materials:
                raise SystemExit(f"fronts.py: material missing: {s}")
            me.materials.append(bpy.data.materials[s])
        me.polygons.foreach_set("material_index", self.m)
        uv = me.uv_layers.new(name="UVMap")
        for p in me.polygons:  # metres: u along the eave or wall foot, v up the slope
            n = p.normal
            h = Vector((-n.y, n.x, 0))
            e = h.normalized() if h.length > 1e-3 else Vector((1, 0, 0))
            s = n.cross(e)
            for li in p.loop_indices:
                c = me.vertices[me.loops[li].vertex_index].co
                uv.data[li].uv = (c.dot(e), c.dot(s))
        import bmesh

        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        bm.to_mesh(me)
        bm.free()
        me.validate()
        me.update()
        ob = bpy.data.objects.new(self.name, me)
        collection.objects.link(ob)
        return ob


# ---------------------------------------------------------------- windows
def glaze(
    b,
    F,
    shape,
    depth=0.22,
    cols=2,
    rows=3,
    border=0.09,
    bar=0.045,
    heavy=(),
    solid=False,
    glass="glass",
    frame="frame",
    rail=None,
):
    """Glass, frame and bars in an opening, `depth` behind the wall face. cols and rows: a number of
    equal panes, or a list
    of the bar places as fractions (0 to 1) of the opening. heavy: column bars by index that are as
    wide as the border.
    solid: bars get side faces (for windows a visitor stands next to)."""
    b.poly(F, [shape], glass, -depth)
    inner = inset(shape, border)
    n = len(shape)
    z = -depth + 0.05
    for i in range(n):
        j = (i + 1) % n
        b.face([F.p(*shape[i], z), F.p(*shape[j], z), F.p(*inner[j], z), F.p(*inner[i], z)], frame)
    if solid:
        b.edge(F, inner, -depth, z, frame, inward=True)
    us, vs = [p[0] for p in shape], [p[1] for p in shape]
    u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)
    cl = [k / cols for k in range(1, cols)] if isinstance(cols, int) else cols
    rl = [k / rows for k in range(1, rows)] if isinstance(rows, int) else rows
    z2 = -depth + 0.035
    for k, c in enumerate(cl):
        u = u0 + (u1 - u0) * c
        s = span_v(inner, u)
        if s:
            h = (border if k in heavy else bar) / 2
            (
                b.box(F, u - h, u + h, s[0], s[1], -depth, z2, frame, "btd")
                if solid
                else b.quad(F, u - h, u + h, s[0], s[1], z2, frame)
            )
    for c in rl:
        v = v0 + (v1 - v0) * c
        s = span_u(inner, v)
        if s:
            h = bar / 2
            z3 = z2 - 0.008
            (
                b.box(F, s[0], s[1], v - h, v + h, -depth, z3, frame, "blr")
                if solid
                else b.quad(F, s[0], s[1], v - h, v + h, z3, frame)
            )
    if rail:  # (v0, v1) fractions: one solid panel across the opening (a name board)
        a, c = (v0 + (v1 - v0) * q for q in rail)
        s = span_u(inner, (a + c) / 2)
        b.box(F, s[0], s[1], a, c, -depth, -depth + 0.08, frame, "blr")


class Wall:
    """One wall plane with all its holes; call build() once, after the last opening."""

    def __init__(self, b, F, outline, mat="wall"):
        self.b, self.F, self.outline, self.mat, self.holes = b, F, outline, mat, []

    def hole(self, shape, depth=0.22, reveal=None, floor=True):
        self.holes.append(shape)
        self.b.edge(self.F, shape, -depth, 0, reveal or self.mat, inward=True)
        return shape

    def window(self, shape, depth=0.22, sill=None, surround=0.0, **k):
        """A hole with its window. sill: how far the sill runs past each side (None: no sill).
        surround: width of a
        raised flat border around the opening."""
        self.hole(shape, depth)
        glaze(self.b, self.F, shape, depth, **k)
        us, v0 = [p[0] for p in shape], min(p[1] for p in shape)
        if sill is not None:
            self.sill(min(us) - sill, max(us) + sill, v0)
        if surround:
            self.surround(shape, surround)

    def sill(self, u0, u1, v, h=0.14, out=0.12, mat="sill"):
        self.b.box(self.F, u0, u1, v - h, v, 0, out, mat, "b")

    def surround(self, shape, w, out=0.05, mat="trim"):
        o = inset(shape, -w)
        n = len(shape)
        for i in range(n):
            j = (i + 1) % n
            self.b.face(
                [
                    self.F.p(*o[i], out),
                    self.F.p(*o[j], out),
                    self.F.p(*shape[j], out),
                    self.F.p(*shape[i], out),
                ],
                mat,
            )
        self.b.edge(self.F, o, 0, out, mat)
        self.b.edge(self.F, shape, 0, out, mat, inward=True)

    def group(self, u, v, n, w, h, gap, sill=0.25, cols=2, rows=(0.25, 0.5, 0.75), **k):
        """n equal windows side by side from u, one sill under all of them."""
        for i in range(n):
            self.window(rect(u + i * (w + gap), v, w, h), cols=cols, rows=list(rows), **k)
        if sill is not None:
            self.sill(u - sill, u + n * w + (n - 1) * gap + sill, v)

    def blind(self, shape, depth, back=None):
        """A blind niche: a hole with a plain back wall."""
        self.hole(shape, depth)
        self.b.poly(self.F, [shape], back or self.mat, -depth)

    def build(self):
        self.b.poly(self.F, [self.outline] + self.holes, self.mat)
        return self


# ---------------------------------------------------------------- trim and roofs
CORNICE = [
    (0, 0),
    (0.0, 0.06),
    (0.35, 0.10),
    (0.35, 0.20),
    (0.75, 0.26),
    (0.75, 0.42),
    (1.0, 0.42),
    (1.0, 0),
]
BELT = [(0, 0), (0, 0.08), (0.22, 0.08), (0.22, 0)]
COPING = [(0, 0), (0, 0.10), (0.16, 0.10), (0.16, 0)]


def band(b, F, u0, u1, v, profile=CORNICE, mat="trim", ends=True, mitre=(0, 0)):
    """A moulding along the wall. profile: (height above v, out) from the bottom up. mitre: 1 at an
    outside corner,
    -1 at an inside corner, 0 a straight end, for (left, right)."""
    for (h0, d0), (h1, d1) in zip(profile, profile[1:], strict=False):
        b.face(
            [
                F.p(u0 - mitre[0] * d0, v + h0, d0),
                F.p(u1 + mitre[1] * d0, v + h0, d0),
                F.p(u1 + mitre[1] * d1, v + h1, d1),
                F.p(u0 - mitre[0] * d1, v + h1, d1),
            ],
            mat,
        )
    if ends:
        prof = [(d, v + h) for h, d in profile]
        if not mitre[1]:
            b.poly(Frame(F.p(u1, 0), F.r), [[(-d, h) for d, h in prof][::-1]], mat)
        if not mitre[0]:
            b.poly(Frame(F.p(u0, 0), -F.r), [prof], mat)


def outline_coping(b, F, pts, w=0.18, out=0.12, back=0.45, mat="sill"):
    """A coping that follows an open line of points (a curved gable top), left to right or right
    to left."""
    if pts[0][0] > pts[-1][0]:
        pts = pts[::-1]
    up = []
    for i, p in enumerate(pts):
        a = Vector(pts[max(i - 1, 0)])
        c = Vector(pts[min(i + 1, len(pts) - 1)])
        t = (c - a).normalized() if (c - a).length > 1e-6 else Vector((1, 0))
        up.append((p[0] - t.y * w, p[1] + t.x * w))
    for i in range(len(pts) - 1):
        a, c, d, e = pts[i], pts[i + 1], up[i + 1], up[i]
        P = F.p
        b.face([P(*a, out), P(*c, out), P(*d, out), P(*e, out)], mat)
        b.face([P(*e, out), P(*d, out), P(*d, -back), P(*e, -back)], mat)
        b.face([P(*c, out), P(*a, out), P(*a, 0), P(*c, 0)], mat)
        b.face([P(*c, -back), P(*a, -back), P(*e, -back), P(*d, -back)], mat)
    for p, q, s in ((pts[0], up[0], 1), (pts[-1], up[-1], -1)):
        f = [F.p(*p, -back), F.p(*p, out), F.p(*q, out), F.p(*q, -back)]
        b.face(f if s > 0 else f[::-1], mat)


def brackets(b, F, u0, u1, v, n, out=1.0, h=0.55, w=0.16, mat="wood"):
    """n eave brackets with a stepped foot; v is the soffit height."""
    for i in range(n):
        u = u0 + (u1 - u0) * (i / (n - 1) if n > 1 else 0.5)
        prof = [
            (0, v - h),
            (0.22, v - h),
            (out * 0.55, v - h * 0.55),
            (out, v - h * 0.4),
            (out, v),
            (0, v),
        ]
        R, L = Frame(F.p(u + w / 2, 0), F.r), Frame(F.p(u - w / 2, 0), -F.r)
        b.poly(R, [[(-d, z) for d, z in prof][::-1]], mat)
        b.poly(L, [prof], mat)
        for (d0, z0), (d1, z1) in zip(prof[:4], prof[1:4], strict=False):
            b.face(
                [
                    F.p(u - w / 2, z0, d0),
                    F.p(u + w / 2, z0, d0),
                    F.p(u + w / 2, z1, d1),
                    F.p(u - w / 2, z1, d1),
                ],
                mat,
            )
        b.quad(F, u - w / 2, u + w / 2, v - h * 0.4, v, out, mat)


def hip(
    b,
    F,
    u0,
    u1,
    d0,
    d1,
    v,
    rise,
    out=1.5,
    fascia=0.32,
    inner=None,
    mat="tile",
    soffit="wood",
    pitch_ridge=None,
):
    """A hip roof over the rectangle u0..u1 by depth d0 (back, negative) .. d1 (front) of frame F.
    v: soffit height at the wall.
    out: overhang all round. fascia: its height. rise: eave to ridge."""
    a, c, e, f = u0 - out, u1 + out, d0 - out, d1 + out
    t = v + fascia
    P = F.p
    cs = [(a, f), (c, f), (c, e), (a, e)]
    for (p, q), (r, s) in zip(cs, cs[1:] + cs[:1], strict=False):
        b.face([P(p, v, q), P(r, v, s), P(r, t, s), P(p, t, q)], soffit)
    b.face([P(p, v, q) for p, q in cs[::-1]], soffit)
    w, dp = c - a, f - e
    k = min(w, dp) / 2
    if w >= dp:
        r0, r1 = (a + k, f - k), (c - k, f - k)
    else:
        r0, r1 = ((a + c) / 2, f - k), ((a + c) / 2, e + k)
    R0, R1 = P(r0[0], t + rise, r0[1]), P(r1[0], t + rise, r1[1])
    A, B, C, D = (P(p, t, q) for p, q in cs)
    sides = (
        [[A, B, R1, R0], [B, C, R1], [C, D, R0, R1], [D, A, R0]]
        if w >= dp
        else [[A, B, R0], [B, C, R1, R0], [C, D, R1], [D, A, R0, R1]]
    )
    for s in sides:
        if (R0 - R1).length < 1e-3 and len(s) == 4:
            s = s[:3]
        b.face(s, mat)


def eave(
    b, F, u0, u1, v, out=1.4, run=3.0, rise=1.2, fascia=0.3, ends=(0, 0), mat="tile", soffit="wood"
):
    """One roof side with a deep eave: soffit, fascia and a tile slope that runs `run` back behind
    the wall and climbs `rise`.
    ends: 1 where the roof turns an outside corner (hip cut), -1 an inside corner (valley cut), 0 a
    plain closed end."""
    t = v + fascia
    P = F.p

    def cut(s, d):
        return ends[s] * d

    def L(d):
        return u0 - cut(0, d)

    def R(d):
        return u1 + cut(1, d)

    b.face([P(L(out), v, out), P(R(out), v, out), P(R(out), t, out), P(L(out), t, out)], soffit)
    b.face([P(R(out), v, out), P(L(out), v, out), P(L(0), v, 0), P(R(0), v, 0)], soffit)
    b.face(
        [
            P(L(out), t, out),
            P(R(out), t, out),
            P(R(-run), t + rise, -run),
            P(L(-run), t + rise, -run),
        ],
        mat,
    )
    for s, u in ((0, u0), (1, u1)):
        if ends[s] == 0:
            q = [P(u, v, 0), P(u, v, out), P(u, t, out), P(u, t + rise * out / (out + run), 0)]
            q += [] if run <= 0 else [P(u, t + rise, -run), P(u, v, -run)]
            b.face(q if s == 0 else q[::-1], soffit)


def pent(
    b, F, u0, u1, v_eave, v_top, out, ends=(1, 1), fascia=0.2, mat="tile", soffit="wood", over=0.0
):
    """A lean-to tile roof against the wall, over an arcade that stands `out` forward. ends: 1
    hipped end, 0 closed end."""
    P = F.p
    t = v_eave + fascia
    a, c = u0, u1
    ia, ic = a + (out if ends[0] else 0), c - (out if ends[1] else 0)
    A, B, C, D = P(a, t, out), P(c, t, out), P(ic, v_top, 0), P(ia, v_top, 0)
    b.face([A, B, C, D], mat)
    b.face([P(a, v_eave, out), P(c, v_eave, out), B, A], soffit)
    b.face([P(a, v_eave, 0), P(c, v_eave, 0), P(c, v_eave, out), P(a, v_eave, out)], soffit)
    for s, u, i in ((0, a, ia), (1, c, ic)):
        q = [P(u, t, 0), P(u, t, out), P(i, v_top, 0)]
        b.face(q if s == 0 else q[::-1], mat if ends[s] else soffit)
        q = [P(u, v_eave, 0), P(u, v_eave, out), P(u, t, out), P(u, t, 0)]
        b.face(q if s == 0 else q[::-1], soffit)


def downpipe(b, F, u, v0, v1, w=0.13, mat="wood", d=0.0):
    b.box(F, u - w / 2, u + w / 2, v0, v1, d, d + w, mat, "btd")


def flat_roof(b, pts, z, mat):
    """A flat roof from world (x, y) points, facing up."""
    f = Frame((0, 0, 0), (0, -1))
    L = [Vector((x, y, 0)) for x, y in pts]
    for t in tessellate_polygon([L]):
        q = [L[k] for k in t]
        ar = (q[1] - q[0]).cross(q[2] - q[0]).z
        if abs(ar) < 1e-7:
            continue
        q = q if ar > 0 else q[::-1]
        b.face([Vector((c.x, c.y, z)) for c in q], mat)
    return f


# ---------------------------------------------------------------- added by hlo-cecels
def mission_gable(u0, u1, v0, shoulder, top, ear=0.5, n=14):
    """Mission gable of CELS: a square ear at each end, a hollow curve, a small step, then a
    round top."""
    uc, h, k = (u0 + u1) / 2, (u1 - u0) / 2, (top - shoulder) / 2.45
    x1, vs = h * 0.53, shoulder + 1.2 * k
    r = x1 - 0.2
    half = [(h, shoulder + 0.3), (h - ear, shoulder + 0.3), (h - ear, shoulder)]
    half += [
        (h - ear - (h - ear - x1) * math.sin(a), vs - (vs - shoulder) * math.cos(a))
        for a in [math.pi / 2 * i / 6 for i in range(1, 7)]
    ]
    half.append((x1, vs + 0.15))
    m = n // 2
    half += [
        (
            r * math.cos(math.pi / 2 * i / m),
            vs + 0.15 + (top - vs - 0.15) * math.sin(math.pi / 2 * i / m),
        )
        for i in range(m + 1)
    ]
    return (
        [(uc - h, v0), (uc + h, v0)]
        + [(uc + x, v) for x, v in half]
        + [(uc - x, v) for x, v in half[-2::-1]]
    )


def hood(b, F, u0, u1, v_eave, v_top, out, fascia=0.24, mat="tile", wood="wood"):
    """A little tiled hood over a window group on two curved brackets."""
    P = F.p
    b.face([P(u0, v_eave, out), P(u1, v_eave, out), P(u1, v_top, 0), P(u0, v_top, 0)], mat)
    b.face(
        [
            P(u0, v_eave - fascia, 0.01),
            P(u1, v_eave - fascia, 0.01),
            P(u1, v_eave - fascia, out),
            P(u0, v_eave - fascia, out),
        ],
        wood,
    )
    b.quad(F, u0, u1, v_eave - fascia, v_eave, out, wood)
    for u, s in ((u0, 0), (u1, 1)):
        q = [
            P(u, v_eave - fascia, 0),
            P(u, v_eave - fascia, out),
            P(u, v_eave, out),
            P(u, v_top, 0),
        ]
        b.face(q if s == 0 else q[::-1], wood)
    v = v_eave - fascia
    prof = [
        (0, v - 1.0),
        (0.17, v - 1.0),
        (0.3, v - 0.55),
        (0.55, v - 0.3),
        (out * 0.8, v - 0.22),
        (out * 0.8, v),
        (0, v),
    ]
    w = 0.11
    for u in (u0 + 0.2, u1 - 0.2):
        b.poly(Frame(P(u + w, 0), F.r), [[(-d, z) for d, z in prof][::-1]], wood)
        b.poly(Frame(P(u - w, 0), -F.r), [prof], wood)
        for (d0, z0), (d1, z1) in zip(prof[:5], prof[1:6], strict=False):
            b.face([P(u - w, z0, d0), P(u + w, z0, d0), P(u + w, z1, d1), P(u - w, z1, d1)], wood)


# ---------------------------------------------------------------- arcade and doors (hlo-cefel)
def arcade(
    b,
    F,
    u0,
    u1,
    v1,
    centres,
    w,
    spring,
    thick=0.5,
    base=1.3,
    mat="wall",
    stone="stone",
    base_out=0.07,
    back=True,
    n=14,
):
    """A free-standing wall from v=0 to v1 with round arches open to the floor, and a stone base
    with a small cap on
    every pier."""
    half = w / 2
    cut = [(u0, 0)]
    for c in centres:
        cut += [(c - half, 0)] + arch(c - half, 0, w, spring, n=n)[2:][::-1] + [(c + half, 0)]
    cut += [(u1, 0), (u1, v1), (u0, v1)]
    b.poly(F, [cut], mat)
    if back:
        B = Frame(F.p(0, 0, -thick), -F.n)
        b.poly(B, [[(-a, c) for a, c in cut][::-1]], mat)
    for c in centres:
        a = arch(c - half, 0, w, spring, n=n)
        b.edge(F, a[1:] + a[:1], -thick, 0, mat, closed=False, inward=True)
    xs = [u0] + [x for c in centres for x in (c - half, c + half)] + [u1]
    for a, c in zip(xs[::2], xs[1::2], strict=False):
        if c - a < 0.05:
            continue
        o = base_out
        le, r = a - (o if a != u0 else 0), c + (o if c != u1 else 0)
        b.box(F, le, r, 0, base, -thick - o, o, stone, "d")
        b.box(F, le - 0.03, r + 0.03, base, base + 0.12, -thick - o - 0.04, o + 0.04, "sill", "")


def doors(
    b,
    F,
    u0,
    u1,
    v0,
    h,
    leaves,
    d,
    panes=(2, 4),
    stile=0.13,
    kick=0.16,
    frame="frame",
    glass="glass",
):
    """Shut door leaves side by side on one plane at depth d: frame-coloured leaves with one
    glazed panel each."""
    b.quad(F, u0, u1, v0, v0 + h, d, frame)
    w = (u1 - u0) / leaves
    for i in range(leaves):
        a, c, e, f = u0 + i * w + stile, u0 + (i + 1) * w - stile, v0 + kick * h, v0 + h - stile
        b.quad(F, a, c, e, f, d + 0.012, glass)
        for k in range(1, panes[0]):
            u = a + (c - a) * k / panes[0]
            b.quad(F, u - 0.02, u + 0.02, e, f, d + 0.03, frame)
        for k in range(1, panes[1]):
            v = e + (f - e) * k / panes[1]
            b.quad(F, a, c, v - 0.02, v + 0.02, d + 0.026, frame)


def railing(b, F, u0, u1, v, d=0.0, h=1.05, step=1.6, mat="North_lantern_black_metal", bars=3):
    """A simple rail: flat posts and bars, seen from both sides."""
    n = max(1, round((u1 - u0) / step))
    for i in range(n + 1):
        u = u0 + (u1 - u0) * i / n
        b.box(F, u - 0.03, u + 0.03, v, v + h, d - 0.03, d + 0.03, mat, "d")
    for k in range(bars):
        z = v + h * (1 - k / bars)
        b.box(F, u0, u1, z - 0.035, z, d - 0.02, d + 0.02, mat, "lr")


def parapet(b, F, u0, u1, v_roof, v_top, thick=0.35, mat="wall", cap="sill"):
    """Top and back of a wall that rises above a flat roof (the front is the wall itself)."""
    B = Frame(F.p(0, 0, -thick), -F.n)
    b.quad(B, -u1, -u0, v_roof, v_top, 0, mat)
    b.box(F, u0, u1, v_top, v_top + 0.08, -thick - 0.04, 0.06, cap, "")


# ---------------------------------------------------------------- columns, scroll gable, bracketed
# eave (hlo-ceuh)
def scroll_gable_line(w, z0, z1):
    """Curved Mission gable outline from its right shoulder over the top to the left one; w is
    the half width."""
    h = z1 - z0
    half = [(w, z0), (w * 0.86, z0)]
    for i in range(1, 7):  # hollow curve up
        t = math.pi / 2 * i / 6
        half.append((w * (0.86 - 0.26 * math.sin(t)), z0 + h * 0.4 * (1 - math.cos(t))))
    half.append((w * 0.56, z0 + h * 0.4))
    half.append((w * 0.56, z0 + h * 0.47))
    for i in range(1, 7):  # round curve to the cap
        t = math.pi / 2 * i / 6
        half.append((w * (0.56 - 0.34 * (1 - math.cos(t))), z0 + h * (0.47 + 0.3 * math.sin(t))))
    half += [(w * 0.2, z0 + h * 0.77), (w * 0.2, z1)]
    return half + [(-x, z) for x, z in reversed(half)]


def lathe(b, F, u, d, prof, mat="stone", n=16):
    """A turned piece standing at (u, d) of a frame. prof: (radius, height) from the bottom up."""
    for (r0, z0), (r1, z1) in zip(prof, prof[1:], strict=False):
        for i in range(n):
            s, t = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            q = [
                F.p(u + r * math.cos(a), z, d - r * math.sin(a))
                for r, z, a in ((r0, z0, s), (r0, z0, t), (r1, z1, t), (r1, z1, s))
            ]
            if r0 < 1e-6:
                q = q[1:]
            elif r1 < 1e-6:
                q = q[:3]
            b.face(q, mat)


def column(b, F, u, d, v0, v1, r=0.44, mat="stone", n=16):
    """Round column with base and cap, about 290 triangles."""
    lathe(
        b,
        F,
        u,
        d,
        [
            (r + 0.16, v0),
            (r + 0.16, v0 + 0.16),
            (r + 0.06, v0 + 0.3),
            (r, v0 + 0.36),
            (r * 0.98, (v0 + v1) / 2),
            (r * 0.86, v1 - 0.42),
            (r + 0.02, v1 - 0.36),
            (r + 0.02, v1 - 0.3),
            (r + 0.16, v1 - 0.16),
            (r + 0.16, v1),
        ],
        mat,
        n,
    )


def ball(b, F, u, d, v, r=0.3, mat="stone"):
    """Ball finial on a short neck; v is the top it stands on."""
    p = [(r * 0.62, v), (r * 0.62, v + 0.12), (r * 0.45, v + 0.16)]
    p += [
        (max(r * math.sin(math.pi * k / 6), 0), v + 0.12 + r - r * math.cos(math.pi * k / 6))
        for k in range(1, 7)
    ]
    lathe(b, F, u, d, p, mat, 10)


def bracketed_eave(
    b, F, u0, u1, v, out=1.25, deep=0.3, gap=1.3, ends=(0, 0), thin=0.36, wood="wood"
):
    """Soffit that rises to a thin outer edge, on brackets; v is the roof edge. The tile slope is
    yours.
    ends as in eave(): 1 outside corner, -1 inside corner, 0 straight."""
    P, vs, ve = F.p, v - deep, v - deep * (1 - thin)
    a, c = u0 - ends[0] * out, u1 + ends[1] * out
    b.face([P(a, ve, out), P(c, ve, out), P(c, v + 0.04, out), P(a, v + 0.04, out)], wood)
    b.face([P(u0, vs, 0), P(u1, vs, 0), P(c, ve, out), P(a, ve, out)], wood)
    k, w, q = max(1, round((u1 - u0 - 0.5) / gap)), 0.09, out - 0.2
    h = vs + (ve - vs) * q / out
    for j in range(k + 1):
        u = u0 + 0.25 + (u1 - u0 - 0.5) * j / k
        b.face(
            [
                P(u - w, vs - 0.26, 0),
                P(u + w, vs - 0.26, 0),
                P(u + w, h - 0.1, q),
                P(u - w, h - 0.1, q),
            ],
            wood,
        )
        b.face([P(u - w, h - 0.1, q), P(u + w, h - 0.1, q), P(u + w, h, q), P(u - w, h, q)], wood)
        b.face(
            [P(u + w, vs - 0.26, 0), P(u + w, vs, 0), P(u + w, h, q), P(u + w, h - 0.1, q)], wood
        )
        b.face(
            [P(u - w, vs - 0.26, 0), P(u - w, h - 0.1, q), P(u - w, h, q), P(u - w, vs, 0)], wood
        )


def roof_tile():
    """The one clay roof tile of all rebuilt buildings: a plain colour the web export keeps
    (MSU_Clay_Tile_Red exports grey),
    with the viewer's tile texture on it by its name. Call it before Build.finish; returns the
    material name."""
    name = "MSU_roof_tile_plain_red"
    if name not in bpy.data.materials:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        s = m.node_tree.nodes["Principled BSDF"]
        s.inputs["Base Color"].default_value = (0.41, 0.13, 0.068, 1)
        s.inputs["Roughness"].default_value = 0.8
        m.diffuse_color = (0.41, 0.13, 0.068, 1)
    return name


# ---------------------------------------------------------------- added by hlo-ceccis
def giant_bay(
    b,
    F,
    uc,
    w,
    w_bay,
    v0,
    v1,
    spring,
    rise,
    bands,
    rows=(),
    out=0.55,
    depth=0.34,
    n=16,
    canopy=0.6,
    cols=4,
    spandrel="frame",
):
    """The tall glass bay of CCIS: a wall piece w_bay wide standing `out` forward from v0 to v1,
    with one arched window
    (w wide, springing at v=spring, rise high) over several storeys, solid red bands at the floors
    (bands: (v low, v high)
    pairs), glazing bars at the heights in rows, and a moulded canopy band under it. The main wall
    behind it needs
    no hole above v0 - canopy; the caller builds the ground storey, the brackets and the raised eave
    (hip) over v1."""
    G = F.moved(d=out)
    a, s = uc - w / 2, v0 + 0.12
    shape = arch(a, s, w, spring - s, rise, n)
    f = Wall(b, G, rect(uc - w_bay / 2, v0, w_bay, v1 - v0))
    h = spring + rise - s
    f.window(
        shape,
        depth,
        cols=cols,
        rows=[(v - s) / h for v in rows],
        border=0.14,
        bar=0.065,
        heavy=(cols // 2 - 1,),
        solid=True,
    )
    f.build()
    for lo, hi in bands:
        b.box(G, a, a + w, lo, hi, -depth, -depth + 0.075, spandrel, "blr")
    for u, right in ((uc - w_bay / 2, False), (uc + w_bay / 2, True)):
        q = [F.p(u, v0, 0), F.p(u, v0, out), F.p(u, v1, out), F.p(u, v1, 0)]
        b.face(q[::-1] if right else q, "wall")
    x = w_bay / 2 + 0.12
    b.box(F, uc - x, uc + x, v0 - canopy, v0 - 0.16, 0, out + 0.12, "trim", "b")
    b.box(F, uc - x - 0.12, uc + x + 0.12, v0 - 0.16, v0, 0, out + 0.26, "trim", "b")
    return shape


# ---------------------------------------------------------------- added by hlo-cefront
def need(name, tag="fronts.py"):
    """The one object whose name starts with `name`; stops the run when there is none or more
    than one."""
    hit = [o for o in bpy.data.objects if o.name.startswith(name)]
    if len(hit) != 1:
        raise SystemExit(f"{tag}: expected one object named {name!r}, found {len(hit)}")
    return hit[0]


def plain(name, rgb, rough=0.8):
    """A plain material the web export keeps; returns its name."""
    if name not in bpy.data.materials:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        s = m.node_tree.nodes["Principled BSDF"]
        s.inputs["Base Color"].default_value = (*rgb, 1)
        s.inputs["Roughness"].default_value = rough
        m.diffuse_color = (*rgb, 1)
    return name


def frame_ab(a, b):
    """(Frame, length) of the wall from a (left, as seen from outside) to b; v is the model
    height."""
    r = Vector((b[0] - a[0], b[1] - a[1]))
    return Frame((a[0], a[1], 0), (r.y, -r.x)), r.length


def clip(ob, gone, cuts=(), near=None):
    """Drop the faces of ob where gone(centre, normal) is true (model coordinates). cuts: (point,
    normal) planes to cut
    along first, only through faces where near(centre) is true. Returns the number of faces
    dropped."""
    import bmesh

    if ob.data.users > 1:
        ob.data = ob.data.copy()
    me, mw = ob.data, ob.matrix_world
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.transform(mw)
    fs = [f for f in bm.faces if near is None or near(f.calc_center_median())] if cuts else []
    for co, no in cuts if fs else ():
        geom = list({x for f in fs if f.is_valid for x in (*f.verts, *f.edges, f)})
        fs = [
            g
            for g in bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no)["geom"]
            if isinstance(g, bmesh.types.BMFace)
        ]
    bad = [f for f in bm.faces if gone(f.calc_center_median(), f.normal)]
    bmesh.ops.delete(bm, geom=bad, context="FACES")
    bm.transform(mw.inverted())
    bm.to_mesh(me)
    bm.free()
    me.update()
    return len(bad)


def backed(w, shape, depth=0.18, back="shadow", **k):
    """Wall.window with a dark backing just behind the glass: the viewer's glass is see-through."""
    w.window(shape, depth, **k)
    w.b.poly(w.F, [shape], back, -depth - 0.03)


def hood_ring(b, F, uc, v, r, w, out=0.07, n=12, d=0.0, mat="trim"):
    """A raised half ring (arch surround) from the springing height v: inner radius r, width w."""
    p = [(math.cos(math.pi * i / n), math.sin(math.pi * i / n)) for i in range(n + 1)]
    for (c0, s0), (c1, s1) in zip(p, p[1:], strict=False):
        a, e = (uc + r * c0, v + r * s0), (uc + r * c1, v + r * s1)
        g, h = (uc + (r + w) * c0, v + (r + w) * s0), (uc + (r + w) * c1, v + (r + w) * s1)
        b.face([F.p(*g, d + out), F.p(*h, d + out), F.p(*e, d + out), F.p(*a, d + out)], mat)
        b.face([F.p(*g, d), F.p(*h, d), F.p(*h, d + out), F.p(*g, d + out)], mat)
        b.face([F.p(*e, d), F.p(*a, d), F.p(*a, d + out), F.p(*e, d + out)], mat)


def letters(b, F, text, u, v, h, d=0.03, mat="frame", arc=None, font=None, res=2):
    """Flat letters, capitals h high, centred at u with their foot at v. arc: radius of a circle
    they stand on (its top at
    v). font: a font already loaded in the file (default: Blender's own)."""
    cu = bpy.data.curves.new("fronts_tmp", "FONT")
    cu.body, cu.size, cu.align_x, cu.resolution_u = text, h / 0.72, "CENTER", res
    if font:
        cu.font = font
    ob = bpy.data.objects.new("fronts_tmp", cu)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    me.calc_loop_triangles()
    for t in me.loop_triangles:
        p = [me.vertices[i].co for i in t.vertices]
        if (p[1] - p[0]).cross(p[2] - p[0]).z < 0:
            p.reverse()
        q = [(c.x, c.y) for c in p]
        if arc:
            q = [((arc + y) * math.sin(x / arc), (arc + y) * math.cos(x / arc) - arc) for x, y in q]
        b.face([F.p(u + x, v + y, d) for x, y in q], mat)
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)
    bpy.data.meshes.remove(me)


def retile(b, ob, old, keep=None, mat="tile"):
    """Move the faces of ob that wear the material `old` into Build b with the shared clay tile (and
    its metre UVs).
    keep(centre): only these are kept, the rest are dropped. Returns how many moved."""
    mw, slots = ob.matrix_world, [m.name if m else "" for m in ob.data.materials]
    if old not in slots:
        raise SystemExit(f"fronts.py: {ob.name} has no material {old}")
    n, i = 0, slots.index(old)
    for p in ob.data.polygons:
        if p.material_index == i and (keep is None or keep(mw @ p.center)):
            b.face([mw @ ob.data.vertices[k].co for k in p.vertices], mat)
            n += 1
    import bmesh

    if ob.data.users > 1:
        ob.data = ob.data.copy()
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == i], context="FACES")
    bm.to_mesh(ob.data)
    bm.free()
    return n


def belfry(b, F, u, d, half, v0, v1, rise=1.5, out=0.75, wall="wall", dark="shadow"):
    """A small square belfry: stucco walls with a round-arched dark opening on each side, under a
    tiled pyramid roof."""
    c = Frame(F.p(u, 0, d), F.n)
    for n in (c.n, c.r, -c.n, -c.r):
        G = Frame(c.p(0, 0) + Vector(n) * half, n)
        w = Wall(b, G, rect(-half, v0, 2 * half, v1 - v0), wall)
        w.blind(arch(-half * 0.45, v1 - 1.95, half * 0.9, 1.0, n=8), 0.3, dark)
        w.build()
    hip(b, c, -half, half, -half, half, v1, rise, out=out, fascia=0.16)


def dormer(b, f, u, d, v, wd=1.9, run=2.6, wall="dorm"):
    """A small gabled dormer: its face at depth d, sill at v; it runs back into the roof."""
    h, g = 1.15, f.moved(u=u, d=d)
    b.poly(
        g,
        [
            [
                (-wd / 2, v - 0.5),
                (wd / 2, v - 0.5),
                (wd / 2, v + h),
                (0, v + h + 0.5),
                (-wd / 2, v + h),
            ]
        ],
        wall,
    )
    b.box(g, -0.68, 0.68, v + 0.12, v + h - 0.08, 0, 0.05, "frame", "b")
    for x in (-0.31, 0.31):
        b.quad(g, x - 0.25, x + 0.25, v + 0.22, v + h - 0.18, 0.06, "glass")
    for s in (-1, 1):
        S = g.side(s * wd / 2, s > 0)
        b.quad(S, *((0, run) if s > 0 else (-run, 0)), v - 0.5, v + h, 0, wall)
        e = wd / 2 + 0.3
        q = [
            g.p(0, v + h + 0.62, 0.35),
            g.p(0, v + h + 0.62, -run),
            g.p(s * e, v + h - 0.02, -run),
            g.p(s * e, v + h - 0.02, 0.35),
        ]
        b.face(q if s < 0 else q[::-1], "tile")
        q = [
            g.p(0, v + h + 0.5, 0.35),
            g.p(s * e, v + h - 0.14, 0.35),
            g.p(s * e, v + h - 0.02, 0.35),
            g.p(0, v + h + 0.62, 0.35),
        ]
        b.face(q if s > 0 else q[::-1], "wood")
