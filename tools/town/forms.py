"""Round and pointed forms for the known buildings of a place: drums, cones, discs, spires, columns
and pillared fronts. Pure: `m` is a mesh.Mesh, heights are metres, points are plan metres."""

import math


def ring(c, r, n=24, turn=0.0):
    """`n` points round `c`, anticlockwise; `turn` in radians is where the first stands."""
    a = [turn + 2 * math.pi * i / n for i in range(n)]
    return [(c[0] + r * math.cos(t), c[1] + r * math.sin(t)) for t in a]


def skin(m, low, high, z0, z1, mat):
    """The faces between two rings of the same number of points."""
    n = len(low)
    for i in range(n):
        a, b, c, d = low[i], low[(i + 1) % n], high[(i + 1) % n], high[i]
        m.poly([(*a, z0), (*b, z0), (*c, z1), (*d, z1)], mat)


def turned(m, c, profile, mat, n=24, turn=0.0):
    """A form turned on the lathe: `profile` is [(radius, height), ...], from below to above, seen
    from outside. A radius of 0 closes it to a point."""
    for (r0, z0), (r1, z1) in zip(profile, profile[1:], strict=False):
        a, b = ring(c, r0, n, turn), ring(c, r1, n, turn)
        if r0 < 1e-6 and r1 < 1e-6:
            continue
        if r1 < 1e-6:
            for i in range(n):
                m.poly([(*a[i], z0), (*a[(i + 1) % n], z0), (*c, z1)], mat)
        elif r0 < 1e-6:
            for i in range(n):
                m.poly([(*c, z0), (*b[(i + 1) % n], z1), (*b[i], z1)], mat)
        else:
            skin(m, a, b, z0, z1, mat)


def column(m, c, r, z0, z1, mat, n=12):
    """A classical column: a base, a shaft that narrows, a capital."""
    b, k = r * 0.5, r * 0.9
    turned(m, c, [(r * 1.35, z0), (r * 1.35, z0 + b), (r, z0 + b * 1.4), (r * 0.86, z1 - k),
                  (r * 1.3, z1 - k * 0.5), (r * 1.3, z1)], mat, n)  # fmt: skip


def openings(m, c, r, n, z0, z1, share, mat, turn=0.0, proud=0.04, every=1):
    """Glass or dark openings, one in each of the `n` sides of a drum, `share` of the side wide;
    `every` 2 leaves each second side without one."""
    a = ring(c, r + proud, n, turn)
    for i in range(0, n, every):
        (ax, ay), (bx, by) = a[i], a[(i + 1) % n]
        k = (1 - share) / 2
        p = (ax + (bx - ax) * k, ay + (by - ay) * k)
        q = (bx - (bx - ax) * k, by - (by - ay) * k)
        m.poly([(*p, z0), (*q, z0), (*q, z1), (*p, z1)], mat)


def front(m, a, b, out, z0, eaves, rise, count, r, mats):
    """A pillared front between the plan points `a` and `b` (the wall's line, the outside on the
    right hand), `out` metres deep: columns, beam and, with `rise`, a pediment. `mats`: column,
    beam, field, roof."""
    shaft, beam, field, roof = mats
    d = math.dist(a, b)
    u = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
    w = (u[1], -u[0])
    at = lambda s, t: (a[0] + u[0] * s + w[0] * t, a[1] + u[1] * s + w[1] * t)  # noqa: E731
    tall = max(0.45, r * 1.6)
    for i in range(count):
        column(m, at(r * 1.5 + (d - 3 * r) * i / max(1, count - 1), out - r * 1.5), r, z0,
               eaves - tall, shaft)  # fmt: skip
    slab = [at(0, 0), at(0, out), at(d, out), at(d, 0)]
    m.prism(slab, eaves - tall, eaves, beam, True, not rise)
    if not rise:
        return
    o = 0.3
    e0, e1 = at(-o, out + o), at(d + o, out + o)
    top0, top1 = at(d / 2, out), at(d / 2, -0.05)
    lip = at(d / 2, out + o)
    m.poly([(*at(0, out), eaves), (*at(d, out), eaves), (*top0, eaves + rise)], field)
    for (p, back), left in (((e0, at(-o, 0)), True), ((e1, at(d + o, 0)), False)):
        q = [(*p, eaves), (*lip, eaves + rise + 0.05), (*top1, eaves + rise + 0.05), (*back, eaves)]
        m.poly(q if left else q[::-1], roof)
        edge = [(*p, eaves - 0.18), (*lip, eaves + rise - 0.13), (*lip, eaves + rise + 0.05),
                (*p, eaves)]  # fmt: skip
        m.poly(edge if left else edge[::-1], beam)
        # the underside of the roof before the gable: the dark line that shows its shape
        foot = at(-o if left else d + o, out)
        under = [(*lip, eaves + rise - 0.13), (*p, eaves - 0.18), (*foot, eaves - 0.18),
                 (*top0, eaves + rise - 0.13)]  # fmt: skip
        m.poly(under if left else under[::-1], beam)


def hood(m, at, z, deep, slate, trim):
    """The little gable over a dormer: `at` gives plan points, along the wall and out from it."""
    m.poly([(*at(-0.85, -0.15), z), (*at(0.85, -0.15), z), (*at(0, -0.15), z + 0.75)], trim)
    for s in (-1, 1):
        eave, ridge = (1.15, z - 0.22), (0.0, z + 0.85)
        q = [(*at(s * w, d), h) for (w, h), d in
             ((eave, 0.25), (ridge, 0.25), (ridge, -2 * deep), (eave, -2 * deep))]  # fmt: skip
        m.poly(q if s < 0 else q[::-1], slate)
        m.poly(q[::-1] if s < 0 else q, trim)


def mansard(m, corners, z0, z1, inset, bays, mats, hoods=False):
    """A steep roof storey on the plan `corners` (four, anticlockwise), with one dormer in each of
    `bays` on every side in turn; `hoods`: each under a small gable, not flat. `mats`: slate, trim,
    glass, the flat top."""
    slate, trim, glass, flat = mats
    n = len(corners)
    sides = [(corners[i], corners[(i + 1) % n]) for i in range(n)]
    unit = [((b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b)) for a, b in sides]
    top = []
    for i, c in enumerate(corners):
        u, w = unit[i], unit[i - 1]  # inward along both sides that meet here
        top.append((c[0] + (u[0] - w[0]) * inset, c[1] + (u[1] - w[1]) * inset))
    for i in range(n):
        j = (i + 1) % n
        m.poly([(*corners[i], z0), (*corners[j], z0), (*top[j], z1), (*top[i], z1)], slate)
        a, u, d = corners[i], unit[i], math.dist(*sides[i])
        w = (u[1], -u[0])  # outward
        for k in range(bays[i]):
            s = d * (k + 0.5) / bays[i]
            at = lambda x, y, s=s, a=a, u=u, w=w: (  # noqa: E731
                a[0] + u[0] * (s + x) + w[0] * y, a[1] + u[1] * (s + x) + w[1] * y)  # fmt: skip
            low, high, deep = z0 + 0.35, z0 + 0.35 + 0.66 * (z1 - z0), inset / 2
            m.box(at(0, -deep), u, (0.85, deep - 0.15), low, high, trim)
            if hoods:
                hood(m, at, high, deep, slate, trim)
            else:
                m.box(at(0, -deep), u, (1.0, deep), high, high + 0.18, trim, True)
            m.box(at(0, -0.11), u, (0.6, 0.03), (low + high) / 2, (low + high) / 2 + 0.06, trim)
            f = [(*at(-0.55, -0.13), low + 0.25), (*at(0.55, -0.13), low + 0.25),
                 (*at(0.55, -0.13), high - 0.2), (*at(-0.55, -0.13), high - 0.2)]  # fmt: skip
            m.poly(f, glass)
    m.poly([(*q, z1) for q in top], flat)
