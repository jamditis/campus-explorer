"""The glazed link between the tower and the east wing, the diagonal passage from it to the porch,
and the pavilion on the garage roof with its bridge to the wing. The white roofs with their glass
ridges are measured from above; the walls stand in courts that no photograph shows. Pure."""

from facade import blocks, ribbons, skirt
from facade.relief import merged

from . import tiers


def body(ring, sides, g, n):
    """A passage as (its roof with the parapet, its walls): a white roof between parapets on the
    `sides`, a buff band under it, tall glass, a band at the floor and one more storey of glass."""
    widths = [g["rim"] if k in sides else 0 for k in range(len(ring))]
    top = blocks.shell(ring, g["band"][0], g["band"][1], inset=widths, roof=g["roof"])
    skins = [ribbons.band(ring, z, [], n) for z in g["low"]]
    count = len(ring)
    bends = ribbons.bends(ring)
    for k in range(count):  # a wall that ends in another building runs on into it
        if k not in sides or k - 1 not in (j if k else j - count for j in sides):
            bends[tuple(round(c, 4) for c in ring[k])] = None
    frames = []
    for k in sides:
        opened = [*g["low"], g["band"]]
        for (_, z0), (z1, _) in zip(opened, opened[1:], strict=False):
            frames += ribbons.frames(ring, k, (z0, z1), n, None, bends)
    glass = ribbons.core(ring, (g["low"][0][1] - 0.4, g["band"][0] + 0.4), n["back"], sides)
    low = merged(*skins)
    return (
        [("wall", top["wall"]), ("white", top["dark"])],
        [*low.items(), ("glass", [f for v in glass.values() for f in v]), ("frame", frames)],
    )


def ridge(p, q, wide, z, high, bars):
    """A low ridge of glass from p to q on a curb, with its bars: (curb, glass, bars)."""
    line, long = blocks.side([p, q], 0)
    w = wide / 2
    curb = ribbons.bar(line, (0.0, long), (-w, w), (z - 0.05, z + 0.12))
    e, h = 0.06, z + 0.12

    def at(a, d, k):
        return (*line.at(a, d), k)

    a0, a1, d = e, long - e, w - e
    feet = [at(a0, -d, h), at(a1, -d, h), at(a1, d, h), at(a0, d, h)]
    r = min(d, (a1 - a0) / 2 - 0.02)
    t0, t1 = at(a0 + r, 0, z + high), at(a1 - r, 0, z + high)
    glass = [
        [feet[0], feet[1], t1, t0],
        [feet[1], feet[2], t1],
        [feet[2], feet[3], t0, t1],
        [feet[3], feet[0], t0],
        feet[::-1],
    ]
    out = []
    for i in range(1, bars):
        a = a0 + r + (a1 - a0 - 2 * r) * i / bars
        for s in (-1, 1):
            foot = [at(a - s * 0.03, s * d, h), at(a + s * 0.03, s * d, h)]
            head = [at(a + s * 0.03, 0, z + high), at(a - s * 0.03, 0, z + high)]
            up = [(x, y, k + 0.035) for x, y, k in (*foot[::-1], *head[::-1])]
            down = [(x, y, k - 0.03) for x, y, k in (*foot[::-1], *head[::-1])]
            out += [up, down[::-1]]
            out += [[down[j], down[(j + 1) % 4], up[(j + 1) % 4], up[j]] for j in range(4)]
    return curb, glass, out


def pyramid(at, half, z, high):
    """A small glass pyramid on a curb, turned 45 degrees: (curb, glass)."""
    (s, u), r = at, half * 2**0.5
    ring = [(s + r, u), (s, u + r), (s - r, u), (s, u - r)]
    curb = blocks.shell(ring, z - 0.05, z + 0.15)
    inner = blocks.drawn_in(ring, [0.08] * 4)
    feet = [(*p, z + 0.15) for p in inner]
    top = (s, u, z + high)
    glass = [[feet[k], feet[(k + 1) % 4], top] for k in range(4)]
    return [f for v in curb.values() for f in v], [*glass, feet[::-1]]


def parts(plan):
    n, made = plan["window"], []
    for g in plan["passages"]:
        ring = [tuple(p) for p in g["ring"]]
        top, low = body(ring, g["sides"], g, n)
        curbs, glass, bars = [], [], []
        for p, q, wide, high, count in g.get("ridges", ()):
            a, b, c = ridge(tuple(p), tuple(q), wide, g["roof"], high, count)
            curbs, glass, bars = curbs + a, glass + b, bars + c
        for at, half, high in g.get("pyramids", ()):
            a, b = pyramid(at, half, g["roof"], high)
            curbs, glass = curbs + a, glass + b
        made.append(
            (
                f"_{g['name']}_roof",
                [*top, ("white", curbs), ("skylight", glass), ("frame", bars)],
                [],
            )
        )
        made.append((f"_{g['name']}_walls_UNVERIFIED", low, []))
    return made + pavilion(plan)


def pavilion(plan):
    """The one-storey block on the garage's roof under a skirt like the wing's."""
    g = plan["pavilion"]
    lip = ribbons.corners([tuple(line) for line in g["lip"]])
    wall = blocks.drawn_in(lip, [g["inset"]] * 4)
    roof = skirt.skirt(lip, g["z"], g["skirt"], closed=True)
    roof["white"] = roof.pop("rim")
    n = plan["window"] | {"roof": "white"}
    walls = tiers.storeys(wall, [0, 1, 2, 3], g["sills"], g["heights"], n)
    return [
        ("_pavilion_roof", list(roof.items()), []),
        ("_pavilion_walls_UNVERIFIED", walls, []),
    ]
