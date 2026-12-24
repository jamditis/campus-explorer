"""The veranda of Bond House on the front and the south side: square posts with moulded heads and
feet, arched braces between them, a beam with the cornice of the house in small, a flat tin roof and
the pedimented bay over the front steps. Pure; faces are rings of (s, u, z) that look out.
"""

import math

from facade import blocks
from facade.gables import pitched, sheet, squared
from facade.lines import Line
from facade.lowroof import tube
from facade.mass import upright
from facade.timbersash import bar

from .joinery import merge

CROWN = [
    (-0.05, -0.18), (0.32, -0.18), (0.32, -0.115), (0.34, -0.10), (0.35, -0.07), (0.385, -0.04),
    (0.395, -0.02), (0.41, -0.015), (0.41, 0.0), (-0.05, 0.0),
]  # fmt: skip
RAKING = [
    (-0.35, -0.10),
    (0.315, -0.10),
    (0.33, -0.07),
    (0.37, -0.04),
    (0.38, -0.02),
    (0.395, -0.015),
    (0.395, 0.0),
    (-0.35, 0.0),
]


def prism(ring, z0, z1):
    a, b = ([(*p, z) for p in ring] for z in (z0, z1))
    return tube([b, a])


def brace(line, a0, a1, z):
    """The arched boards between two posts: a foot with a round cusp on either post, a quarter bow,
    and a level run with a knob in the middle."""
    r, t, mid = z["reach"], z["thick"], (a0 + a1) / 2
    rise, n = z["top"] - z["spring"], 8

    def bow(size, high, start):
        return [
            (a0 + start + size * (1 - math.cos(f)), z["spring"] + high * math.sin(f))
            for f in (0.5 * math.pi * k / n for k in range(n + 1))
        ]

    foot, c = z["foot"], z["cusp"]
    over = [(a0, z["spring"]), *bow(r, rise, 0.0)[1:]]
    under = bow(r, rise - t, 0.055)[::-1]
    cusp = [(a0 + 0.05, foot + 0.17), (a0 + c, foot + 0.135), (a0 + c + 0.005, foot + 0.10)]
    cusp += [(a0 + c - 0.015, foot + 0.065), (a0 + 0.04, foot + 0.045), (a0 + 0.015, foot)]
    knob = [
        (mid - z["knob"] * math.cos(f), z["top"] - t - 0.035 * math.sin(f))
        for f in (math.pi * k / 6 for k in range(7))
    ]
    left = [*under, *cusp, (a0, foot)]  # from the middle down to the post
    right = [(a0 + a1 - a, h) for a, h in left]
    top = [(a0 + a1 - a, h) for a, h in over]
    ring = [*over, *top[::-1], *right[::-1], *knob[::-1], *left][::-1]
    half = z["wide"] / 2
    return upright(line, ring, (-half, half))


def frames(plan):
    """Posts and braces of the front, the bay and the south side."""
    p, b = plan["posts"], plan["brace"]
    shaft = [(p["half"], p["feet"]), (p["half"], plan["head"][0][1] + 0.02)]
    rows = {"south": [], "front": [], "bay": []}
    u0 = plan["line"][1][1] + p["back"]
    s0 = plan["line"][0][0] + p["back"]
    places = {
        "front": [(s, u0) for s in p["front"]],
        "bay": [(s, plan["line"][3][1] + p["back"]) for s in p["bay"]],
        "south": [(s0, u) for u in p["side"]],
    }
    for name, spots in places.items():
        for at in spots:
            rows[name] += squared(at, shaft, 0.02)
            rows[name] += squared(at, plan["head"]) + squared(at, plan["foot"])
    rows["bay"] += squared(places["bay"][0], plan["collar"])
    h = p["half"] - 0.005

    def between(line, stops, skip=()):
        out = []
        for k, (x, y) in enumerate(zip(stops, stops[1:], strict=False)):
            if k not in skip:
                out += brace(line, x + h, y - h, b)
        return out

    rows["front"] += between(Line((0.0, u0), 0), p["front"], (3,))
    rows["bay"] += between(Line((0.0, places["bay"][0][1]), 0), p["bay"])
    for s, sign in ((p["bay"][0], 270), (p["bay"][1], 90)):
        line = Line((s, 0.0), sign)
        stops = [places["bay"][0][1], u0]
        rows["bay"] += between(line, sorted(-u if sign == 270 else u for u in stops))
    south = [-u for u in p["side"][::-1]]
    rows["south"] += between(Line((s0, 0.0), 270), [*south, -u0])
    return rows


def beams(plan):
    """The beam on the posts, the soffit and the cornice along the roof's edge."""
    b, path = plan["beam"], [tuple(p) for p in plan["line"]]
    n = len(path)
    (z0, z1), (y0, y1), w = b["z"], b["band"], b["wide"]
    faces = blocks.strip(path, [(-w, z0), (0.0, z0), (0.0, z1), (-w, z1)], [0.0] * n)
    faces += blocks.strip(
        path, [(-w - 0.015, y0), (0.02, y0), (0.02, y1), (-w - 0.015, y1)], [0.0] * n
    )
    return faces + blocks.strip(path, CROWN, [plan["eave"]] * n)


def ceiling(plan):
    e = 0.1  # inside the beam's face
    ring = [
        (-2.11 + e, 6.45),
        (-2.11 + e, -2.41 + e),
        (4.47 + e, -2.41 + e),
        (4.47 + e, -3.85 + e),
        (7.40 - e, -3.85 + e),
        (7.40 - e, -2.41 + e),
        (11.79 - e, -2.41 + e),
        (11.79 - e, 0.05),
        (0.05, 0.05),
        (0.05, 6.45),
    ]
    z = plan["beam"]["z"][1] - 0.03
    return prism(ring, z, z + 0.05)


def roof(plan):
    """The flat roof of the front and the south side, which meet on a hip, and the bay's gable."""
    r, g, z = plan["roof"], plan["bay"], plan["eave"] + 0.002
    u0, s0, k = r["front"], r["south"], r["slope"]

    def front(s, u):
        return s, u, z + k * (u - u0)

    def south(s, u):
        return s, u, z + k * (s - s0)

    inner = 0.08  # the sheets run into the wall
    corner = s0 + (inner - u0)  # where the hip meets the front wall's line
    a = [front(s0, u0), front(r["north"], u0), front(r["north"], inner), front(corner, inner)]
    b = [south(s0, r["end"]), south(s0, u0), south(corner, inner), south(corner, r["end"])]
    tin = sheet([a, b], 0.03)
    m, top = g["ridge"]
    low, c0, c1 = top - g["fall"] * g["half"], g["front"], g["back"]
    left = [(m - g["half"], c0, low), (m, c0, top), (m, c1, top), (m - g["half"], c1, low)]
    right = [(m, c0, top), (m + g["half"], c0, low), (m + g["half"], c1, low), (m, c1, top)]
    return {"tin": tin, "lead": sheet([left, right], 0.03)}


def pediment(plan):
    g = plan["bay"]
    line = Line((0.0, plan["line"][3][1]), 0)
    m, top = g["ridge"][0], g["ridge"][1] - 0.03
    faces = pitched(line, (m, top), g["fall"], g["half"] - 0.01, RAKING)
    foot, half = plan["eave"] - 0.05, (top - 0.03 - plan["eave"] + 0.05) / g["fall"]
    half = min(half, g["half"] - 0.45)
    ring = [
        (m - half, foot),
        (m + half, foot),
        (m + half, top - 0.03 - g["fall"] * half),
        (m, top - 0.03),
        (m - half, top - 0.03 - g["fall"] * half),
    ]
    return faces + upright(line, ring, (-0.02, 0.2))


def platform(plan):
    """The floor with its rounded edge and the boards under it."""
    f, line = plan["floor"], plan["line"]
    e = f["out"]
    (s0, u1), (_, u0) = line[0], line[1]
    u1 -= 0.08  # it ends at the foundation of the rear wing
    s1, z, front = line[6][0], f["z"], plan["steps"]["u"][0]
    (b0, b1) = plan["steps"]["s"]

    def ring(o):
        w = 0.05 - (e - o)  # the platform's sides stand in the stone blocks
        return [
            (s0 - o, u1),
            (s0 - o, u0 - o),
            (b0 - w, u0 - o),
            (b0 - w, front - o + e),
            (b1 + w, front - o + e),
            (b1 + w, u0 - o),
            (s1 + o + 0.045, u0 - o),
            (s1 + o + 0.045, 0.05),
            (0.05, 0.05),
            (0.05, u1),
        ]

    floor = prism(ring(e), z - f["thick"], z)
    skirt = prism(ring(e - f["nose"]), z - f["thick"] - f["board"], z - f["thick"] + 0.01)
    wall = prism(
        ring(e - f["nose"] - plan["skirt"]["back"]), plan["skirt"]["foot"], z - f["thick"] - 0.1
    )
    return {
        "floor": floor,
        "trim": [*skirt, *slats(plan, ring(e - f["nose"] - 0.03), z - f["thick"] - f["board"])],
        "dark": wall,
    }


def slats(plan, ring, top):
    """Upright boards with gaps before the dark space under the floor, from the south end round the
    front to the north end; between the stone blocks the steps close it."""
    k, faces = plan["skirt"], []
    for i in (0, 1, 5, 6):
        line, long = blocks.side(ring, i)
        n = round(long / k["beat"])
        for j in range(n):
            a = (j + 0.5) * long / n
            faces += bar(
                line, (a - k["slat"] / 2, a + k["slat"] / 2), (k["foot"], top + 0.02), (0.0, 0.03)
            )
    return faces


def stair(plan):
    """Stone steps between two stone blocks under the posts of the bay."""
    t, b = plan["steps"], plan["blocks"]
    top, (u0, u1), n = plan["floor"]["z"], t["u"], t["count"]
    rise, going = (top - t["low"]) / n, (u0 - u1) / (n - 1)
    section = [(u0 + 0.3, t["foot"]), (u0 + 0.3, top - rise)]
    for k in range(1, n):
        u, h = u0 - k * going, top - k * rise
        section += [(u, h), (u, h - rise)]
    section[-1] = (u1, t["foot"])
    left, right = ([(s, u, z) for u, z in section] for s in t["s"])
    steps = tube([right, left])
    stone = []
    for s in b["s"]:
        z0, z1 = b["z"]
        stone += blocks.box(s, b["u"], (z0, z1 - b["cap"]))
        # the cap stands out on the three sides that show, not over the steps
        out = (s[0] - 0.03, s[1]) if s[0] < 5 else (s[0], s[1] + 0.03)
        stone += blocks.box(out, (b["u"][0] - 0.03, b["u"][1]), (z1 - b["cap"], z1))
    return [*steps, *stone]


def parts(plan):
    rows = frames(plan)
    shown = merge(
        {"trim": [*rows["front"], *rows["bay"], *beams(plan), *ceiling(plan), *pediment(plan)]},
        roof(plan),
    )
    return [
        ("", list(shown.items()), []),
        ("_south_posts_UNVERIFIED", [("trim", rows["south"])], []),
        ("_floor_and_skirt_UNVERIFIED", list(platform(plan).items()), []),
        ("_front_steps_UNVERIFIED", [("stone", stair(plan))], []),
    ]
