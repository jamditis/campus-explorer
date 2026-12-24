"""The machines in the sunk roof of Schmitt Hall: beige units, the galvanised ducts round them, a
dish on its stand, a green box, a lamp on the well's wall and a floodlight on a pole. Pure: a part
is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that looks out."""

import math

from facade import blocks

SEAM = 1.5  # m between the seams of the machines' casings


def machines(plan):
    out, floor = {}, plan["floor"]
    for i, (key, kind, s, u, top) in enumerate(plan["boxes"]):
        faces = out.setdefault(key, [])
        lift = (0.25 if kind == "unit" else 0.1) + 0.02 * (i % 5)  # no two in one plane
        if kind == "unit":  # casings in lengths, with a shadow between them, on two rails
            n = max(1, round((s[1] - s[0]) / SEAM))
            step = (s[1] - s[0]) / n
            for k in range(n):
                a = s[0] + k * step, s[0] + (k + 1) * step - 0.03
                faces += blocks.box(a, u, (floor + lift, top))
            inner = (s[0] + 0.06, s[1] - 0.09), (u[0] + 0.06, u[1] - 0.06)
            faces += blocks.box(*inner, (floor + lift + 0.06, top - 0.06))
            for v in (u[0] + 0.33, u[1] - 0.53):
                out.setdefault("galvanised", []).extend(
                    blocks.box(
                        (s[0] + 0.1, s[1] - 0.1), (v, v + 0.2), (floor - 0.02, floor + lift + 0.05)
                    )
                )
        else:
            faces += blocks.box(s, u, (floor + lift, top))
            n, edge = max(2, math.ceil((s[1] - s[0]) / 3) + 1), 0.10 + 0.017 * (i % 9)
            for k in range(n):  # the feet
                a = s[0] + edge + k * (s[1] - s[0] - 0.1 - 2 * edge) / (n - 1)
                faces += blocks.box(
                    (a, a + 0.1), (u[0] + edge, u[1] - edge), (floor - 0.02, floor + lift + 0.03)
                )
    return out


def dish(plan):
    """A shallow bowl that looks along `way`, on a mast with a brace."""
    d, floor = plan["dish"], plan["floor"]
    (s, u, z), r, deep = d["at"], d["radius"], d["deep"]
    n = math.hypot(*d["way"])
    w = [c / n for c in d["way"]]
    flat = math.hypot(w[0], w[1])
    a = [-w[1] / flat, w[0] / flat, 0.0]
    b = [w[1] * a[2] - w[2] * a[1], w[2] * a[0] - w[0] * a[2], w[0] * a[1] - w[1] * a[0]]

    def ring(q, out, sides=20):
        turn = [2 * math.pi * i / sides for i in range(sides)]
        return [
            tuple(c + q * (math.cos(t) * i + math.sin(t) * j) + out * k
                  for c, i, j, k in zip((s, u, z), a, b, w, strict=True))
            for t in turn
        ]  # fmt: skip

    rows = [ring(0.12 * r, 0.0), ring(0.5 * r, 0.25 * deep), ring(r, deep)]
    rows += [ring(r, deep + 0.03), ring(0.5 * r, 0.25 * deep + 0.03), ring(0.12 * r, 0.03)]
    back, front = (
        [[p[i - 1], p[i], q[i], q[i - 1]] for p, q in pairs for i in range(len(p))]
        for pairs in (zip(rows[:4], rows[1:4], strict=False), zip(rows[3:], rows[4:], strict=False))
    )
    head = tuple(c + 0.95 * r * k for c, k in zip((s, u, z), w, strict=True))
    rods = [("galvanised", 0.09, (s, u, floor), (s, u, z - 0.1)),
            ("galvanised", 0.05, (s, u, z - 0.6), (s, u, z))]  # fmt: skip
    rods += [("galvanised", 0.02, rows[2][i], head) for i in (2, 9, 15)]
    rods.append(("white", 0.08, head, tuple(c + 0.2 * k for c, k in zip(head, w, strict=True))))
    base = blocks.box((s - 0.7, s + 0.7), (u - 0.7, u + 0.7), (floor - 0.02, floor + 0.15))
    return {
        "round galvanised": back,
        "round white": front,
        "white": [rows[-1]],
        "galvanised": [rows[0][::-1], *base],
    }, rods


def mast(plan):
    """The pole at the well's north-east corner: a small box on its top and over it a floodlight
    that leans along the roof."""
    m = plan["mast"]
    (s, u), (z0, z1), b, lamp = m["at"], m["z"], m["box"] / 2, m["lamp"]
    faces = blocks.box((s - b, s + b), (u - b, u + b), (z1 - 0.01, z1 + 2 * b))
    (e0, h0), (e1, h1), thick, half = *lamp["ends"], lamp["thick"], lamp["wide"] / 2
    side = [(e0, h0), (e0 + thick, h0), (e1 + thick, h1), (e1, h1)]
    near, far = ([(s + e, v, z1 + h) for e, h in side] for v in (u - half, u + half))
    faces += [near, far[::-1]]
    faces += [[near[i], near[i - 1], far[i - 1], far[i]] for i in range(4)]
    rods = [("galvanised", 0.03, (s, u, z0), (s, u, z1))]
    rods.append(("galvanised", 0.02, (s, u, z1 + b), (s + e0 + thick, u, z1 + h0 + 0.03)))
    return faces, rods


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    bowl, rods = dish(plan)
    v = plan["lamp"]
    (s, u), (z0, z1) = v["at"], v["z"]
    rods.append(("galvanised", 0.05, (s, u, z0), (s, u, z1)))
    head = blocks.box((s - 0.2, s + 0.2), (u - 0.6, u + 0.05), (z1 - 0.05, z1 + 0.1))
    faces, more = mast(plan)
    return [
        ("_machines", list(machines(plan).items()), []),
        ("_dish_and_lamp", [*bowl.items(), ("white", head)], rods),
        ("_mast", [("galvanised", faces)], more),
        ("_hood_UNVERIFIED", [("galvanised", blocks.box(*(plan["hood"][k] for k in "suz")))], []),
    ]
