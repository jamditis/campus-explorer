"""The fence of the closed building site at the old Webster Hall: steel posts, white mesh between
them, plain colour fields where its banners hang, closed gates, the black silt fence behind it, the
site's sign as a blank board, and the two red posts at the broad walk. The pictures and words on the
real banners are the university's and are left out. And the tall dry grass behind the fence.

Few flat faces: nobody comes closer than the fence. The shapes are pure geometry
(tests/py/test_sciencesite.py): every function returns solids as (material, corners, faces), the
faces wound anticlockwise from outside."""

import math

try:
    import kit
except ImportError:  # outside Blender: the tests use the pure part
    kit = None

# material: (kind, name, colour, roughness, metal)
PAINTS = {
    "steel": ("metal", "rail_b4b7ba", "#b4b7ba", 0.45, 0.5),
    "white": ("paint", "goal_white", "#e6e6e2", 0.5, 0.0),
    "red": ("paint", "goal_rim", "#c0432a", 0.5, 0.0),
    "black": ("metal", "black_steel", "#1e1f21", 0.55, 0.4),
    "maroon": ("paint", "banner_962b47", "#962b47", 0.7, 0.0),
    "navy": ("paint", "banner_24303f", "#24303f", 0.7, 0.0),
    "teal": ("paint", "banner_1f5560", "#1f5560", 0.7, 0.0),
    "straw": ("mulch", "a39459", "#a39459", 1.0, 0.0),
    "weed": ("mulch", "6c7a3a", "#6c7a3a", 1.0, 0.0),
    "pale": ("paint", "banner_a7b4b9", "#a7b4b9", 0.7, 0.0),
}
POST, STRONG = 0.06, 0.09  # width of a post, and of the posts at corners and gates
PROUD = 0.035  # the cloth stands this far off the fence's middle line, on each side
FIELD = 0.012  # and a colour field this far off the cloth
SILT = (0.3, 0.7)  # the silt fence: how far behind the fence, and how high
BLADES = 4  # of a tuft of tall grass


def post(x, y, foot, top, wide):
    """A square post that starts 0.3 m under the ground."""
    h = wide / 2
    ring = [(x - h, y - h), (x + h, y - h), (x + h, y + h), (x - h, y + h)]
    points = [(*p, foot - 0.3) for p in ring] + [(*p, top) for p in ring]
    sides = [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)]
    return "steel", points, [(4, 5, 6, 7), *sides]


def shift(p, q, off):
    """The points `p` and `q` moved `off` metres to the right of the way from `p` to `q`."""
    long = math.hypot(q[0] - p[0], q[1] - p[1])
    n = ((q[1] - p[1]) / long * off, -(q[0] - p[0]) / long * off)
    return [(a[0] + n[0], a[1] + n[1], a[2]) for a in (p, q)]


def sheet(p, q, low, high, paint, off):
    """An upright rectangle from `p` to `q`, seen from the right of that way when `off` is above
    nought, from the left when it is below; its edges `low` and `high` over the two feet."""
    a, b = shift(p, q, off)
    points = [(*a[:2], a[2] + low), (*b[:2], b[2] + low), (*b[:2], b[2] + high)]
    points.append((*a[:2], a[2] + high))
    return paint, points, [(0, 1, 2, 3) if off > 0 else (3, 2, 1, 0)]


def cloth(p, q, low, high, paint="white"):
    """A cloth on both sides of the fence between two posts."""
    return [sheet(p, q, low, high, paint, PROUD), sheet(p, q, low, high, paint, -PROUD)]


def at(line, s):
    """The point `s` metres along `line` ([x, y, foot], ...)."""
    for p, q in zip(line, line[1:], strict=False):
        long = math.dist(p[:2], q[:2])
        if s <= long + 1e-6:
            return tuple(a + (b - a) * s / long for a, b in zip(p, q, strict=True))
        s -= long
    return tuple(line[-1])


def side(plan, low, high, tall):
    """One straight side: its posts, the cloth between them and the colour fields outside (on the
    right of the way the side is written)."""
    line, out = plan["line"], []
    for i, p in enumerate(line[:-1]):
        out.append(post(*p, p[2] + tall, POST if i else STRONG))
        if not plan.get("gate"):
            out += cloth(p, line[i + 1], low, high)
    for start, end, paint in plan.get("fields", ()):
        p, q = at(line, start), at(line, end)
        out.append(sheet(p, q, low + 0.1, high - 0.1, paint, PROUD + FIELD))
    return out


def leaf(p, q, low, high, tall):
    """A closed gate leaf: a post at each end, its cloth and the rail across its middle."""
    mid = low + 0.55 * (high - low)
    out = [post(*p, p[2] + tall, STRONG), post(*q, q[2] + tall, STRONG)]
    for away in (1, -1):
        out.append(sheet(p, q, mid - 0.03, mid + 0.03, "steel", away * (PROUD + FIELD)))
    return out


def silt(line):
    """The low black cloth behind a side, seen from both sides."""
    out = []
    for p, q in zip(line, line[1:], strict=False):
        back = shift(p, q, -SILT[0])
        out += [sheet(*back, -0.1, SILT[1], "black", off) for off in (0.01, -0.01)]
    return out


def board(p, q):
    """The site's sign: a blank pale board on two posts."""
    out = [
        post(*x, x[2] + 1.9, STRONG) for x in (at([p, q], 0.3), at([p, q], math.dist(p, q) - 0.3))
    ]
    for off in (0.07, -0.07):
        out.append(sheet(p, q, 0.65, 2.0, "white", off))
    return out


def things(plan):
    """All solids of the plan part."""
    low, high = plan["cloth"]
    out = []
    for one in plan["sides"]:
        out += side(one, low, high, plan["high"])
        if one["name"] in plan["silt"]:
            out += silt(one["line"])
    for p, q in plan["gates"]:
        out += leaf(p, q, low, high, plan["high"])
    out += board(*plan["sign"])
    for p in plan["bollards"]:
        out.append(("red", *post(*p, p[2] + 0.83, 0.13)[1:]))
    return out


def tuft(x, y, foot, high, paint="straw"):
    """A tuft of tall grass: four broad blades that lean out round a middle, seen from both sides.
    It turns with its place, so no two stand alike."""
    turn = math.radians((x * 71 + y * 37) % 360)
    out = []
    for i in range(BLADES):
        a = turn + i * math.tau / BLADES + 0.3 * math.sin(7 * x + 3 * i)
        c, d = math.cos(a), math.sin(a)
        top = high * (0.7 + 0.3 * abs(math.sin(5 * y + 2 * i)))
        lean, wide = 0.45 * high, 0.1
        points = [
            (x - wide * d, y + wide * c, foot - 0.05),
            (x + wide * d, y - wide * c, foot - 0.05),
            (x + lean * c, y + lean * d, foot + top),
        ]
        out += [(paint, points, [(0, 1, 2)]), (paint, points, [(2, 1, 0)])]
    return out


def tufts(plan):
    """All tufts of the plan part: the dry ones and, among them, the green `weeds`."""
    named = (("straw", plan["tufts"]), ("weed", plan.get("weeds", ())))
    return [one for paint, places in named for at in places for one in tuft(*at, paint)]


def build_grass(plan, name):
    """The tall grass as one object. Its normals point up, so a blade takes the light the ground
    under it takes and does not stand on it as a dark spike."""
    b = kit.Builder(name)
    for paint, points, faces in tufts(plan):
        kind, called, colour, rough, metal = PAINTS[paint]
        b.faces(points, faces, kit.mat(kind, called, kit.srgb(colour), rough, metal))
    ob = b.finish(weld=0.0, recalc=False)
    me = ob.data
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.normals_split_custom_set([(0.0, 0.0, 1.0)] * len(me.loops))
    return [ob]


def build(plan, name):
    """One object with a slot for each colour."""
    b = kit.Builder(name)
    for paint, points, faces in things(plan):
        kind, called, colour, rough, metal = PAINTS[paint]
        b.faces(points, faces, kit.mat(kind, called, kit.srgb(colour), rough, metal))
    return [b.finish(weld=0.0, recalc=False)]
