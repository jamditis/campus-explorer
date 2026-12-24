"""The fieldstone of the Drop-In Center: the north chimney with its wide sloping foot, the chimney
on the west front, the low block at the north-west corner.

Pure; a part is (label, [(material key, faces), ...], rods).
"""

from facade import rubble
from facade.carved import Side
from facade.masonry import prism
from facade.relief import merged

TONES = ["stone", "stone", "stone", "umber", "ochre", "grey", "grey"]


IN = 0.014  # m: how far the plain core stands back behind the joints of its stones


def core(s, u, z, e=IN):
    (s0, s1), (u0, u1) = ((c[0] + e, c[1] - e) for c in (s, u))
    return prism([(s0, u0), (s1, u0), (s1, u1), (s0, u1)], *z)


def wall(plan, face, heading, places, z, seed, tops=None, stone="stone"):
    """Stones over one side of a block. `tops` gives the heights at both ends where they differ."""
    side = Side(face, heading)
    a0, a1 = side.a(places)
    t0, t1 = tops or (z[1], z[1])
    if side.sign < 0:
        t0, t1 = t1, t0
    ring = [(a0, z[0]), (a1, z[0]), (a1, t1), (a0, t0)]
    return rubble.panel(side.line, ring, plan[stone], seed, TONES)


def crowned(s, u, z):
    """The mortar wash on top of a chimney."""
    e = 0.05
    return core((s[0] + e, s[1] - e), (u[0] + e, u[1] - e), (z - 0.05, z + 0.03))


def north(plan):
    v = plan["north"]
    s, u, top, foot = v["stack"]["s"], v["stack"]["u"], v["top"], v["foot"]
    b = v["base"]
    (z0, z1), front, back = b["z"], b["front"], b["wall"]
    k = (z1 - z0) / (back - front)

    def at(s_):
        return z0 + k * (s_ - front)

    out = [{"mortar": [*core(s, u, (foot + 0.05, top)), *crowned(s, u, top)]}]
    out += [
        wall(plan, s[0], 270, u, (at(s[0]), top), 11),
        wall(plan, u[0], 0, (s[0], back), (z1 - 0.1, 142.62), 12),
        wall(plan, u[0], 0, s, (142.62, top), 18),
        wall(plan, u[1], 180, (s[0], back), (z1 - 0.1, 142.62), 13, stone="far"),
        wall(plan, u[1], 180, s, (142.62, top), 19, stone="far"),
        wall(plan, s[1], 90, u, (142.7, top), 14, stone="far"),
    ]
    ring = [(front + IN, foot), (back, foot), (back, z1), (front + IN, at(front + IN))]
    near, far = ([(x, w, z) for x, z in ring] for w in (b["u"][0] + IN, b["u"][1] - IN))
    n = len(ring)
    rim = [[near[i], near[i - 1], far[i - 1], far[i]] for i in range(n)]
    slope = rim.pop(n - 1)
    out.append({"mortar": [near, far[::-1], *rim, slope]})
    out += [
        wall(plan, front, 270, b["u"], (foot + 0.3, z0), 15),
        wall(plan, b["u"][0], 0, (front, back), (foot + 0.3, z1), 16, (z0, z1), "low"),
        wall(plan, b["u"][1], 180, (front, back), (foot + 0.3, z1), 17, (z0, z1), "far"),
    ]
    lid, deep = [], 0.05  # the slabs of the slope, a little proud of the stones
    e = 0.03
    cross = [
        (front - e, at(front - e)),
        (back, z1),
        (back, z1 + deep),
        (front - e, at(front - e) + deep),
    ]
    for w in ((b["u"][0] - e, u[0] + 0.02), (u[1] - 0.02, b["u"][1] + e)):
        a, c = ([(x, y, z) for x, z in cross] for y in w)
        lid += [a, c[::-1], *([a[i], a[i - 1], c[i - 1], c[i]] for i in range(n))]
    cross = [
        (front - e, at(front - e)),
        (s[0] + 0.02, at(s[0] + 0.02)),
        (s[0] + 0.02, at(s[0] + 0.02) + deep),
        (front - e, at(front - e) + deep),
    ]
    a, c = ([(x, y, z) for x, z in cross] for y in (u[0] + 0.02, u[1] - 0.02))
    lid += [a, c[::-1], *([a[i], a[i - 1], c[i - 1], c[i]] for i in range(n))]
    out.append({"cap": lid})
    f0, f1 = v["flash"]
    out.append(
        {"copper": core((s[0] - 0.032, s[1] + 0.032), (u[0] - 0.032, u[1] + 0.032), (f0, f1), 0)}
    )
    return out


def block(plan):
    v = plan["block"]
    (s0, s1), u, (z0, z1) = v["s"], v["u"], v["z"]
    foot, k = plan["north"]["foot"], (z1 - z0) / (0.34 - s0)
    ring = [(s0 + IN, foot), (s1, foot), (s1, z0 + k * (s1 - s0)), (s0 + IN, z0 + k * IN)]
    near, far = ([(x, w, z) for x, z in ring] for w in (u[0] + IN, u[1]))
    n = len(ring)
    rim = [[near[i], near[i - 1], far[i - 1], far[i]] for i in range(n)]
    e = 0.04
    top = [
        (s0 - e, z0 - k * e),
        (s1, z0 + k * (s1 - s0)),
        (s1, z0 + k * (s1 - s0) + 0.03),
        (s0 - e, z0 - k * e + 0.03),
    ]
    a, c = ([(x, y, z) for x, z in top] for y in (u[0] - e, u[1]))
    slate = [a, c[::-1], *([a[i], a[i - 1], c[i - 1], c[i]] for i in range(n))]
    return [
        {"mortar": [near, far[::-1], *rim], "slate": slate},
        wall(plan, s0, 270, u, (foot + 0.3, z0), 21),
        wall(plan, u[0], 0, (s0, s1), (foot + 0.3, z1), 22, (z0, z0 + k * (s1 - s0)), "low"),
    ]


def west(plan):
    v = plan["west"]
    s, u, top, foot = v["stack"]["s"], v["stack"]["u"], v["top"], v["foot"]
    b = v["base"]
    (b0, b1), bu, (z0, z1) = b["s"], b["u"], b["z"]
    out = [
        {
            "mortar": [
                *core(s, u, (z0 - 0.1, top)),
                *crowned(s, u, top),
                *core((b0, b1), (bu[0] + 0.006, bu[1] - 0.03), (foot, z0)),
            ]
        }
    ]
    out += [
        wall(plan, u[0], 0, s, (z0, top), 31),
        wall(plan, s[0], 270, u, (z1, top), 32),
        wall(plan, s[1], 90, u, (140.2, top), 33, stone="far"),
        wall(plan, u[1], 180, s, (140.75, top), 34, stone="far"),
        wall(plan, b0, 270, (bu[0], 0.0), (foot + 0.2, z0), 35, stone="low"),
        wall(plan, bu[0], 0, (b0, b1), (foot + 0.2, z0), 36, stone="low"),
    ]
    e, t = 0.03, 0.05
    ring = [(b0 - e, z0), (s[0] + 0.03, z1), (s[0] + 0.03, z1 + t), (b0 - e, z0 + t)]
    out.append({"cap": slab(ring, (bu[0] - e, bu[1]))})
    ring = [(b0 + IN, z0 - 0.02), (s[0] + 0.05, z0 - 0.02), (s[0] + 0.05, z1 + 0.01)]
    out[0]["mortar"] += slab(ring, (bu[0] + IN + 0.02, bu[1] - 0.02))
    # a bent sheet of pale metal that leads the eave's water off the shoulder
    ring = [
        (s[0] - 0.3, z0 + 0.07),
        (s[0] - 0.12, z0 + 0.09),
        (s[0] + 0.03, z1 + 0.2),
        (s[0] - 0.05, z1 + 0.2),
    ]
    out.append({"sheet": slab(ring, (bu[0] - 0.06, bu[0] - 0.03))})
    return out


def slab(ring, u):
    """A closed bar across the front with the outline `ring`, (s, z) anticlockwise."""
    near, far = ([(x, w, z) for x, z in ring] for w in u)
    return [
        near,
        far[::-1],
        *([near[i], near[i - 1], far[i - 1], far[i]] for i in range(len(ring))),
    ]


def parts(plan):
    made = merged(*north(plan), *block(plan), *west(plan))
    return [("", list(made.items()), [])]
