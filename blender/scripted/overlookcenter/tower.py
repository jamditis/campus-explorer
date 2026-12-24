"""The octagonal tower: its storeys of ribbon windows, the four slabs of mirror glass before its
axes, the hipped metal roof with a slot in each axis slope and a sunk plant deck, the lift shaft
behind the east slab. Pure; the numbers count from the tower's centre."""

from facade import blocks, ribbons
from facade.lowroof import pipe
from facade.relief import merged
from facade.skirt import seamed

from . import tiers

WAYS = {"east": (1, 0), "north": (0, 1), "west": (-1, 0), "south": (0, -1)}


def round_centre(plan, way, points):
    """Points (out, across) of the slope that looks `way` as places of the frame; `across` runs to
    the left as one looks out."""
    (cs, cu), (x, y) = plan["centre"], WAYS[way]
    return [(cs + o * x - a * y, cu + o * y + a * x) for o, a in points]


def octagon(plan, axis, diagonal):
    cs, cu = plan["centre"]
    lines = []
    for k in range(8):
        x, y = ribbons._unit(45 * k)
        lines.append((45 * k, cs * x + cu * y + (diagonal if k % 2 else axis)))
    return ribbons.corners(lines)  # side k looks 45 k degrees from +s


def shaft(plan):
    """The tower's own storeys in a south half, that photographs show over the tiers, and a north
    half. They meet behind the west and the east slab."""
    n, ring, made = plan["window"] | {"roof": "deck"}, octagon(plan, *plan["wall"]), []
    cs, cu = plan["centre"]
    west, east = (ring[4][0], cu), (ring[0][0], cu)  # ring[4]: north end of the west side
    south = [west, *ring[5:], ring[0], east]
    north = [east, *ring[1:5], west]
    foot, soffit, top = plan["heights"]
    sills = plan["sills"]
    over = [z for z in sills if z >= plan["over"]]
    level = [plan["over"] - n["band"], soffit, top]
    n["last"] = plan["last"]
    m = n | {"vents": plan["vents"]}
    seen = tiers.storeys(south, [0, 1, 2, 3, 4], over, level, m, ribbons.bends(ring))
    seen += [("blind", blinds(plan, south)), ("dark", gaps(plan, south, plan["gaps"]))]
    made.append(("_tower", seen, []))
    level = [foot, soffit, top]
    made.append(
        (
            "_tower_north_UNVERIFIED",
            tiers.storeys(north, [0, 1, 2, 3, 4], sills, level, n, ribbons.bends(ring)),
            [],
        )
    )
    return made


def blinds(plan, ring):
    """The pale panes of the top storey, just before the glass."""
    n, out = plan["window"], []
    d, z = (n["back"] - 0.02, n["back"] + 0.05), (plan["sills"][-1] + 0.05, plan["heights"][1])
    for k, a in plan["blinds"]:
        out += ribbons.bar(ribbons.side(ring, k)[0], a, d, z)
    return out


def gaps(plan, ring, places, d=(-0.013, 0.05)):
    """The dark gaps in the lowest band over the upper tier's roof: `places` are [side, along]."""
    z, out = plan["over"], []
    for k, a in places:
        out += ribbons.bar(ribbons.side(ring, k)[0], a, d, (z - 1.0, z - 0.02))
    return out


def slab(plan, way):
    """One slab: buff bands with ribbon windows at its foot, over them mirror glass."""
    g, n = plan["slab"], plan["window"] | {"groove": plan["slab"]["groove"]}
    f, h, c = g["front"], g["half"], g["chamfer"]
    ring = round_centre(
        plan,
        way,
        [(g["back"], -h), (f - c, -h), (f, -h + c), (f, h - c), (f - c, h), (g["back"], h)],
    )
    sides, foot, pieces = [0, 1, 2, 3, 4], plan["feet"][way], []
    glass = g["glass"]
    if foot < glass:
        sills = [z for z in plan["sills"] if g["first"][way] <= z < glass]
        skins, frames = [], []
        inner = (tuple(round(c, 4) for c in ring[k]) for k in (0, -1))
        bends = ribbons.bends(ring) | dict.fromkeys(inner)  # the ends run on into the tower
        e = 0.02  # clear of the tower's own bands, which run into these at the inner corners
        for i, sill in enumerate(sills):
            low = foot if i == 0 else sill - n["band"] + e
            skins.append(ribbons.band(ring, (low, sill - e), sides, n))
            for k in sides:
                head = (sills[i + 1] if i + 1 < len(sills) else glass) - n["band"]
                frames += ribbons.frames(ring, k, (sill, head), n, None, bends)
        skins.append(ribbons.band(ring, (glass - n["band"] + e, glass), sides, n))
        core = ribbons.core(ring, (sills[0] - 0.4, glass - 0.5), n["back"], sides)
        pieces += [*merged(*skins).items(), ("frame", frames)]
        pieces.append(("glass", [f for faces in core.values() for f in faces]))
    low = max(foot, glass)
    box = blocks.shell(ring, low, g["top"], inset=g["rim"], roof=g["deck"])
    pieces += [("mirror", box["wall"]), ("deck", box["dark"])]
    lines = [
        f for k in sides for f in ribbons.grid(ring, k, (low + 0.02, g["top"] - 0.02), g["rows"], g)
    ]
    pieces.append(("line", lines))
    if way == "south":  # on the upper tier's roof it stands on a band as the walls beside it do
        out = blocks.drawn_in(ring, [-0.06] * 5 + [0.0])
        curb = blocks.shell(out, foot - 0.05, plan["over"])
        pieces.append(("wall", [f for v in curb.values() for f in v]))
        pieces.append(("dark", gaps(plan, out, g["gaps"])))
    return pieces


def lift(plan):
    """The shaft over the roof's east slope, of the glass of the slab before it."""
    g, r = plan["slab"], plan["lift"]
    f, h, c = r["front"], r["half"], r["chamfer"]
    ring = round_centre(
        plan,
        "east",
        [(r["back"], -h), (f - c, -h), (f, -h + c), (f, h - c), (f - c, h), (r["back"], h)],
    )
    box = blocks.shell(ring, *r["z"], inset=0.3, roof=r["deck"])
    rows = [z + 0.02 for z in [*g["rows"], *r["rows"]]]  # clear of the slab's lines beside them
    lines = [
        f
        for k in range(5)
        for f in ribbons.grid(ring, k, (r["z"][0] + 0.02, r["z"][1] - 0.02), rows, g)
    ]
    return [("mirror", box["wall"]), ("white", box["dark"]), ("line", lines)]


def roof(plan):
    """The hipped roof as one closed body, and its seams: {what: faces}. An axis slope is a
    rectangle in plan, a diagonal one a triangle that ends at a corner of the level top."""
    r = plan["roof"]
    lip, z, half, top, zt = r["lip"], r["z"], r["half"], r["top"], r["ridge"]
    fall = (zt - z) / (lip[0] - top)
    low, well = z - r["fascia"], r["well"]
    out = {k: [] for k in ("green", "fascia", "soffit", "dark", "white")}

    def p(way, o, a, h):
        return (*round_centre(plan, way, [(o, a)])[0], h)

    def on(o):
        return z + (lip[0] - o) * fall

    s0, s1, w = r["slot"]["foot"], r["slot"]["back"], r["slot"]["half"]
    for way in WAYS:
        q = [p(way, lip[0], a, z) for a in (-half, half)]
        m0, m1 = ([p(way, o, a, on(o)) for a in (-half, -w, w, half)] for o in (s0, s1))
        t = [p(way, top, a, zt) for a in (-top, top)]
        out["green"] += [
            [q[0], q[1], m0[3], m0[2], m0[1], m0[0]],
            [m0[0], m0[1], m1[1], m1[0]],
            [m0[2], m0[3], m1[3], m1[2]],
            [m1[0], m1[1], m1[2], m1[3], t[1], t[0]],
        ]
        shelf = on(s0)
        b = [p(way, s1, a, shelf) for a in (-w, w)]
        out["white"].append([m0[1], m0[2], b[1], b[0]])
        out["dark"].append([b[0], b[1], m1[2], m1[1]])
        out["green"] += [[m0[1], b[0], m1[1]], [b[1], m0[2], m1[2]]]
        rim = [p(way, well, a, zt) for a in (-well, well)]
        bottom = [p(way, well, a, r["floor"]) for a in (-well, well)]
        out["fascia"].append([t[0], t[1], rim[1], rim[0]])
        out["dark"].append([rim[0], rim[1], bottom[1], bottom[0]])
    ways = list(WAYS)
    for way, turn in zip(ways, [*ways[1:], ways[0]], strict=True):
        up = [p(turn, o, -half, on(o)) for o in (lip[0], s0, s1)]
        down = [p(way, o, half, on(o)) for o in (s1, s0, lip[0])]
        out["green"].append([*up, p(way, top, top, zt), *down])
    out["white"].append([p(way, well, -well, r["floor"]) for way in ways])
    corners = [q for way in ways for q in (p(way, lip[0], -half, z), p(way, lip[0], half, z))]
    n = len(corners)
    for i in range(n):
        a, b = corners[i], corners[(i + 1) % n]
        out["fascia"].append([(*a[:2], low), (*b[:2], low), b, a])
    out["soffit"].append([(*c[:2], low) for c in reversed(corners)])
    return out


def slots(plan):
    """The slats at the back of the roof's slots."""
    r = plan["roof"]
    s0, s1, w = r["slot"]["foot"], r["slot"]["back"], r["slot"]["half"]
    fall = (r["ridge"] - r["z"]) / (r["lip"][0] - r["top"])
    shelf = r["z"] + (r["lip"][0] - s0) * fall
    head = r["z"] + (r["lip"][0] - s1) * fall
    slats = []
    for way in WAYS:
        p, q = round_centre(plan, way, [(s1, -w), (s1, w)])
        line = ribbons.wall_line(p, q)
        count = r["slot"]["slats"]
        for i in range(count):
            h = shelf + (i + 0.5) * (head - shelf) / count
            slats += ribbons.bar(line, (0.05, 2 * w - 0.05), (-0.05, 0.02), (h - 0.035, h + 0.035))
        for i in range(1, 6):
            a = i * 2 * w / 6
            slats += ribbons.bar(
                line, (a - 0.05, a + 0.05), (-0.08, 0.02), (shelf - 0.02, head - 0.03)
            )
    return slats


def antennas(plan):
    """What two photographs show on the roof's south and east edge: upright panels and dishes."""
    r, (cs, cu) = plan["roof"], plan["centre"]
    panels, round_, posts = [], [], []
    for s, u, long, wide, z0, z1 in r["panels"]:
        s, u = cs + s, cu + u
        panels += blocks.box((s - long / 2, s + long / 2), (u - wide / 2, u + wide / 2), (z0, z1))
        skin, ends = blocks.turned((s, u), [(0.05, r["ridge"] - 0.3), (0.05, z1 - 0.1)], 8)
        posts += [*skin, *ends]
    for s, u, z, radius in r["dishes"]:
        s, u = cs + s, cu + u
        skin, ends = pipe([(s, u - 0.1, z), (s, u + 0.16, z)], radius, 16)
        round_ += [*skin, *ends]
        skin, ends = blocks.turned((s, u + 0.05), [(0.04, r["ridge"] - 0.3), (0.04, z)], 8)
        posts += [*skin, *ends]
    return [("white", panels + round_), ("steel", posts)]


def well(plan):
    """The masts round the roof's top and the plant in its well."""
    r, (cs, cu) = plan["roof"], plan["centre"]
    masts, plant = [], []
    for s, u, high in r["masts"]:
        skin, ends = blocks.turned((cs + s, cu + u), [(0.07, r["ridge"] - 0.4), (0.07, high)], 8)
        masts += [*skin, *ends]
        if high > 174.5:  # a flat aerial panel at the top of the taller ones
            masts += blocks.box(
                (cs + s - 0.17, cs + s + 0.17),
                (cu + u - 0.2, cu + u + 0.2),
                (high - 1.7, high + 0.1),
            )
    for s, u, long, wide, high in r["plant"]:
        plant += blocks.box(
            (cs + s - long / 2, cs + s + long / 2),
            (cu + u - wide / 2, cu + u + wide / 2),
            (r["floor"] - 0.02, high),
        )
    return [("white", masts), ("steel", plant)]


def parts(plan):
    made = shaft(plan)
    for way in ("west", "south"):
        made.append((f"_slab_{way}", slab(plan, way), []))
    for way in ("north", "east"):
        made.append((f"_slab_{way}_UNVERIFIED", slab(plan, way), []))
    made.append(("_lift_shaft", lift(plan), []))
    sheet = roof(plan)
    slope = [f for f in sheet["green"] if _tilted(f)]
    made.append(("_roof", [*sheet.items(), *seamed(slope, plan["skirt"], "green").items()], []))
    made.append(("_roof_louvres", [("wall", slots(plan))], []))
    made.append(("_roof_well_UNVERIFIED", well(plan), []))
    made.append(("_roof_antennas", antennas(plan), []))
    return made


def _tilted(ring):
    """Whether a face is a slope of the roof: it rises, and it does not stand upright."""
    n = [0.0, 0.0, 0.0]
    for p, q in zip(ring, [*ring[1:], ring[0]], strict=True):
        for k in range(3):
            i, j = (k + 1) % 3, (k + 2) % 3
            n[k] += (p[i] - q[i]) * (p[j] + q[j]) / 2
    size = sum(c * c for c in n) ** 0.5
    return 0.3 < n[2] / size < 0.98
