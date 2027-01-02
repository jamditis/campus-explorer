"""Furniture and fittings of a drawn floor from one line of plan data each. Pure Python (no bpy).

A floor's `fitout` is a list of sets {"kind", "at": [x, y], "face": degrees from east, "count",
"pitch", "rows", "row_pitch", ...}. A set stands with its middle at `at` and looks along `face` (a
desk's sitter looks that way; a sofa's back is behind it; a display hangs on the wall behind it).
`count` sets stand side by side, `rows` of them one behind the other. `furnish` turns the list into
ordinary `items`, one object a floor for every part of the same finish, each with its `boxes`, so
the build and the indoor walking graph read them as they read any other item. What stands in a room
is a guess by the room's size and its neighbours (UNVERIFIED) unless the plan's notes say more.
"""

import math

import auditorium
import broadcast
import office
import restroom
import studio

MAPLE = "#d2b183"
WHITE, OAK, DARK, STEEL = "#e9e8e4", "#b98f5e", "#2b2d31", "#a9abad"
SCREEN, RED, GREY, BLUE = "#1a2333", "#a5282f", "#8b8f94", "#3b5f8a"


class Frame:
    """Places in a set's own frame: s to the right of someone who looks along `face`, d ahead."""

    def __init__(self, at, face, z):
        a = math.radians(face)
        self.at, self.z = at, z
        self.f = (math.cos(a), math.sin(a))
        self.r = (math.sin(a), -math.cos(a))

    def xy(self, s, d):
        x, y = self.at[:2]
        return (x + self.r[0] * s + self.f[0] * d, y + self.r[1] * s + self.f[1] * d)

    def ring(self, points):
        out = [self.xy(s, d) for s, d in points]
        n = len(out)
        twice = sum(
            out[i][0] * out[(i + 1) % n][1] - out[(i + 1) % n][0] * out[i][1] for i in range(n)
        )
        return out if twice > 0 else out[::-1]

    def moved(self, s, d, turn=0.0):
        g = Frame(self.xy(s, d), 0.0, self.z)
        c, t = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        for k in ("f", "r"):
            x, y = getattr(self, k)
            setattr(g, k, (x * c - y * t, x * t + y * c))
        return g

    def box(self, s0, s1, d0, d1, z0, z1, part, kind, colour):
        ring = self.ring([(s0, d0), (s1, d0), (s1, d1), (s0, d1)])
        return (part, kind, colour, ring, self.z + z0, self.z + z1)


def _chair(f, colour=GREY, back=None, star=False):
    """A chair on a column, its sitter looking ahead; `back`: the back's own colour; with `star` it
    stands on five arms, as an office chair does."""
    rest = ("back" if back else "seat", "plastic", back or colour)
    if star:
        return [
            f.box(-0.24, 0.24, -0.22, 0.24, 0.43, 0.50, "seat", "plastic", colour),
            f.box(-0.22, 0.22, -0.27, -0.23, 0.56, 1.02, *rest),
            f.box(-0.03, 0.03, -0.27, -0.22, 0.45, 0.60, *rest),
            *(f.box(s - 0.02, s + 0.02, -0.05, 0.0, 0.46, 0.67, *rest) for s in (-0.27, 0.27)),
            *(f.box(s - 0.04, s + 0.04, -0.13, 0.12, 0.67, 0.70, *rest) for s in (-0.27, 0.27)),
            *office.star(f),
        ]
    return [
        f.box(-0.23, 0.23, -0.22, 0.22, 0.42, 0.48, "seat", "plastic", colour),
        f.box(-0.21, 0.21, -0.25, -0.21, 0.52, 0.90, *rest),
        f.box(-0.03, 0.03, -0.03, 0.03, 0.03, 0.42, "metal", "metal", STEEL),
        f.box(-0.22, 0.22, -0.22, 0.22, 0.01, 0.03, "metal", "metal", STEEL),
    ]


def _monitor(f, z=0.73, w=0.56):
    return [
        f.box(-w / 2, w / 2, 0.0, 0.03, z + 0.10, z + 0.44, "screens", "paint", SCREEN),
        f.box(-0.03, 0.03, 0.03, 0.06, z, z + 0.25, "metal", "metal", STEEL),
    ]


def _pedestal(f, s, deep):
    """Three drawers under a desk's top, their fronts to the sitter."""
    out = [f.box(s - 0.2, s + 0.2, 0.06, deep - 0.06, 0.02, 0.69, "drawers", "metal", "#9a9da1")]
    for z in (0.24, 0.46):
        out.append(f.box(s - 0.2, s + 0.2, 0.055, 0.06, z, z + 0.012, "dark", "metal", DARK))
    return out


def desk(f, e):
    """A desk with a monitor (`monitor`: 0 for none) and its chair, white or with a light `wood`
    top; with `drawers` that top lies on two sets of drawers. `screen` is the height of a grey
    panel behind it; `seat` 0 leaves the chair out (the other arm of an L)."""
    w, deep = e.get("width", 1.5), e.get("depth", 0.72)
    if e.get("drawers"):
        out = [f.box(-w / 2, w / 2, 0.0, deep, 0.70, 0.73, "maple", "wood", MAPLE)]
        out += _pedestal(f, -w / 2 + 0.24, deep) + _pedestal(f, w / 2 - 0.24, deep)
    else:
        top = ("maple", "wood", MAPLE) if e.get("wood") else ("top", "plastic", WHITE)
        out = [f.box(-w / 2, w / 2, 0.0, deep, 0.70, 0.73, *top)]
        for s in (-w / 2 + 0.02, w / 2 - 0.05):
            out.append(f.box(s, s + 0.03, 0.05, deep - 0.05, 0.0, 0.70, "metal", "metal", STEEL))
    if e.get("screen"):
        tall = ("cloth", "plastic", "#84888d")
        out.append(f.box(-w / 2, w / 2, deep, deep + 0.04, 0.0, e["screen"], *tall))
    n = e.get("monitor", 1)
    for i in range(n):
        out += _monitor(f.moved((i - (n - 1) / 2) * 0.6, deep - 0.25))
    if not e.get("seat", 1):
        return out
    return out + _chair(f.moved(0.0, -0.28), e.get("chair", GREY), e.get("back"), e.get("star"))


def table(f, e):
    """A table with `seats` chairs along each long side (0: none) and `ends` at its short ends.
    `top` is its colour when it is not of wood; a `round` one stands with one end to a wall and has
    a half circle at the other (to the right of `face`). With `legs` "pipe" it is two dark wood tops
    on black pipes."""
    w, deep, n = e.get("width", 1.8), e.get("depth", 0.9), e.get("seats", 3)
    colour, back = e.get("chair", GREY), e.get("back")
    finish = ("top", "plastic", e["top"]) if e.get("top") else ("wood", "wood", OAK)
    if e.get("round"):
        return _round_table(f, w, deep, finish) + [
            x
            for side, turn in ((-1, 0.0), (1, 180.0))
            for i in range(n)
            for x in _chair(
                f.moved(-w / 2 + (i + 0.6) * w / n, side * (deep / 2 + 0.22), turn), colour, back
            )
        ]
    if e.get("legs") == "pipe":
        out = office.pipe_table(f, w, deep)
    else:
        out = [f.box(-w / 2, w / 2, -deep / 2, deep / 2, 0.71, 0.75, *finish)]
        for s in (-w / 2 + 0.25, w / 2 - 0.31):
            leg = (s, s + 0.06, -deep / 2 + 0.1, deep / 2 - 0.1, 0.0, 0.71)
            out.append(f.box(*leg, "metal", "metal", STEEL))
    for i in range(n):
        s = (i - (n - 1) / 2) * w / n
        out += _chair(f.moved(s, -deep / 2 - 0.22), colour, back)
        out += _chair(f.moved(s, deep / 2 + 0.22, 180.0), colour, back)
    if e.get("ends"):
        out += _chair(f.moved(-w / 2 - 0.25, 0.0, -90.0), colour, back)
        out += _chair(f.moved(w / 2 + 0.25, 0.0, 90.0), colour, back)
    return out


def mic_table(f, e):
    """A table for a recorded talk: `seats` chairs along each long side, each with a microphone on
    a boom before it, and a small mixer at one end."""
    e = {"width": 1.6, "depth": 0.85, "seats": 2, "top": broadcast.TOP, **e}
    w, deep, n = e["width"], e["depth"], e["seats"]
    out = table(f, e) + broadcast.mixer(f.moved(w / 2 - 0.44, 0.0, 90.0), w=0.36)
    for i in range(n):
        s = (i - (n - 1) / 2) * w / n
        out += broadcast.microphone(f.moved(s, -deep / 2))
        out += broadcast.microphone(f.moved(s, deep / 2, 180.0))
    return out


def radio_desk(f, e):
    """The desk of a radio host with guests across it (broadcast.py)."""
    return broadcast.radio_desk(f, e, lambda g: _chair(g, e.get("chair", DARK)))


def _round_table(f, w, deep, finish):
    r = deep / 2
    turn = [math.radians(a) for a in range(-90, 91, 15)]
    ring = [(-w / 2, -r), *((w / 2 - r + r * math.cos(a), r * math.sin(a)) for a in turn)]
    top = (*finish, f.ring([*ring, (-w / 2, r)]), f.z + 0.71, f.z + 0.75)
    foot = ("dark", "metal", DARK)
    return [
        top,
        f.box(-w / 2 + 0.3, -w / 2 + 0.38, -r + 0.25, r - 0.25, 0.0, 0.71, *foot),
        f.box(w / 2 - r - 0.05, w / 2 - r + 0.05, -0.05, 0.05, 0.0, 0.71, *foot),
        f.box(w / 2 - r - 0.3, w / 2 - r + 0.3, -0.3, 0.3, 0.0, 0.03, *foot),
    ]


def panel(f, e):
    """Something flat before the wall behind `at`: a red wall, a whiteboard, a felt panel, a
    picture (`patches`: [s, z, width, height, colour] on it), or, away from a wall, a low screen."""
    w, z, h, d = e.get("width", 1.8), e.get("base", 0.0), e.get("height", 1.2), e.get("depth", 0.02)
    colour = e.get("colour", GREY)
    name = "panel_" + colour[1:]
    out = [f.box(-w / 2, w / 2, 0.0, d, z, z + h, name, e.get("finish", "paint"), colour)]
    if e.get("frame"):
        r = 0.03
        rail = ("dark", "metal", DARK) if e["frame"] == "dark" else ("metal", "metal", STEEL)
        out.append(f.box(-w / 2 - r, w / 2 + r, 0.0, d - 0.005, z - r, z + h + r, *rail))
    laid = []  # none share a plane where they overlap: a patch lies before the ones it covers
    for s, up, wide, tall, tint in e.get("patches", []):
        patch = ("patch_" + tint[1:], "paint", tint)
        under = [
            n
            for x, y, w1, h1, n in laid
            if abs(s - x) < (wide + w1) / 2 and up < y + h1 and y < up + tall
        ]
        laid.append((s, up, wide, tall, max(under, default=0) + 1))
        front = d + 0.003 * laid[-1][4]
        out.append(f.box(s - wide / 2, s + wide / 2, d, front, z + up, z + up + tall, *patch))
    return out


def chair(f, e):
    """A chair on its own, its sitter looking along `face`."""
    return _chair(f, e.get("colour", GREY), e.get("back"), e.get("star"))


def bench(f, e):
    """A classroom table with `seats` chairs on one side, all looking ahead."""
    w, n = e.get("width", 1.6), e.get("seats", 2)
    out = [f.box(-w / 2, w / 2, 0.0, 0.6, 0.70, 0.73, "top", "plastic", WHITE)]
    for s in (-w / 2 + 0.05, w / 2 - 0.09):
        out.append(f.box(s, s + 0.04, 0.05, 0.55, 0.0, 0.70, "metal", "metal", STEEL))
    for i in range(n):
        out += _chair(f.moved((i - (n - 1) / 2) * w / n, -0.26), e.get("chair", GREY))
        if e.get("monitor"):
            out += _monitor(f.moved((i - (n - 1) / 2) * w / n, 0.35), w=0.5)
    return out


def sofa(f, e):
    w, colour = e.get("width", 1.8), e.get("colour", GREY)
    part = dict([("part", "sofa_" + colour[1:]), ("kind", "plastic"), ("colour", colour)])
    return [
        f.box(-w / 2, w / 2, -0.35, 0.35, 0.12, 0.42, **part),
        f.box(-w / 2, w / 2, -0.42, -0.22, 0.42, 0.80, **part),
        f.box(-w / 2 - 0.12, -w / 2, -0.42, 0.35, 0.12, 0.60, **part),
        f.box(w / 2, w / 2 + 0.12, -0.42, 0.35, 0.12, 0.60, **part),
        f.box(-w / 2, w / 2, -0.32, 0.30, 0.01, 0.12, "dark", "metal", DARK),
    ]


def low_table(f, e):
    w, deep = e.get("width", 0.9), e.get("depth", 0.5)
    return [
        f.box(-w / 2, w / 2, -deep / 2, deep / 2, 0.38, 0.42, "wood", "wood", OAK),
        f.box(-w / 3, w / 3, -deep / 4, deep / 4, 0.01, 0.38, "dark", "metal", DARK),
    ]


def cabinet(f, e):
    """A closed cabinet or a rack with its back at `at`."""
    w, deep, h = e.get("width", 0.9), e.get("depth", 0.45), e.get("height", 1.9)
    colour = e.get("colour", "#c9c7c0")
    n = max(1, round(w / 0.45))
    out = [f.box(-w / 2, w / 2, 0.0, deep, 0.0, h, "cabinet_" + colour[1:], "metal", colour)]
    for i in range(1, n):
        s = -w / 2 + i * w / n
        out.append(
            f.box(s - 0.006, s + 0.006, deep, deep + 0.004, 0.05, h - 0.05, "dark", "metal", DARK)
        )
    return out


def display(f, e):
    """A screen on the wall behind `at`."""
    w, z = e.get("width", 1.7), e.get("height", 1.1)
    h = w * 0.5625
    return [
        f.box(
            -w / 2 - 0.03, w / 2 + 0.03, 0.0, 0.05, z - 0.03, z + h + 0.03, "dark", "metal", DARK
        ),
        f.box(-w / 2, w / 2, 0.05, 0.06, z, z + h, "screens", "paint", SCREEN),
    ]


def light(f, e):
    """A strip of light, `length` along `face`, its top `height` over the floor; with `width` a
    panel in the ceiling."""
    half, z, w = e.get("length", 2.4) / 2, e.get("height", 2.9), e.get("width", 0.12) / 2
    return [f.box(-w, w, -half, half, z - 0.03, z, "light", "paint", "#f6f7fb")]


def lift_door(f, e):
    """The two steel leaves and the maroon frame of a lift on the wall behind `at`, `base` over the
    floor (the floor of a landing half a storey up)."""
    maroon = ("frame", "paint", "#592d28")
    steel = ("steel", "metal", "#b9bcbf")
    z = e.get("base", 0.0)
    return [
        f.box(-0.62, -0.55, 0.0, 0.05, z, z + 2.2, *maroon),
        f.box(0.55, 0.62, 0.0, 0.05, z, z + 2.2, *maroon),
        f.box(-0.55, 0.55, 0.0, 0.05, z + 2.13, z + 2.2, *maroon),
        f.box(-0.55, -0.005, 0.0, 0.03, z, z + 2.13, *steel),
        f.box(0.005, 0.55, 0.0, 0.03, z, z + 2.13, *steel),
        f.box(0.72, 0.82, 0.0, 0.02, z + 1.0, z + 1.2, *steel),
    ]


def u_desk(f, e):
    """Desks in a U, open on the side it looks to: `at` is the middle of its back, on the outside.
    A dark panel runs round the outside; the sitters look out at it, their monitors before it."""
    w, deep, d = e.get("width", 7.6), e.get("depth", 7.2), 0.75
    panel = ("panel", "plastic", "#3c4148")
    out = [
        f.box(-w / 2, w / 2, 0.0, 0.05, 0.0, 1.2, *panel),
        f.box(-w / 2, w / 2, 0.05, d, 0.70, 0.74, "top", "plastic", WHITE),
    ]
    for side in (-1, 1):
        s0, s1 = sorted((side * w / 2, side * (w / 2 - 0.05)))
        out.append(f.box(s0, s1, 0.05, deep, 0.0, 1.2, *panel))
        s0, s1 = sorted((side * (w / 2 - 0.05), side * (w / 2 - d)))
        out.append(f.box(s0, s1, d, deep, 0.70, 0.74, "top", "plastic", WHITE))
        out.append(f.box(s0, s1, deep - 0.04, deep, 0.0, 0.70, "top", "plastic", WHITE))
        n = int((deep - d - 0.2) / 1.25)
        for i in range(n):
            g = f.moved(
                side * (w / 2 - d), d + 0.75 + i * (deep - d - 0.9) / max(n - 1, 1), -90.0 * side
            )
            out += _monitor(g.moved(0.0, 0.45)) + _chair(g.moved(0.0, -0.3))
    n = int((w - 2 * d - 0.4) / 1.25)
    for i in range(n):
        g = f.moved((i - (n - 1) / 2) * 1.3, d, 180.0)
        out += _monitor(g.moved(0.0, 0.45)) + _chair(g.moved(0.0, -0.3))
    return out


STRIPES = 0.42  # from one thin stripe of a carpet to the next


def rug(f, e):
    """A floor finish 1 cm thick: `width` by `depth` round `at`, or the plan's own `ring`. It may
    have thin `stripes` across its width: colours, one after the other, `pitch` apart."""
    colour = e.get("colour", "#5f6670")
    name = "floor_" + colour[1:]
    w, deep = e.get("width", 3.0) / 2, e.get("depth", 2.0) / 2
    out = [f.box(-w, w, -deep, deep, 0.0, 0.01, name, e.get("finish", "rubber"), colour)]
    if e.get("ring"):
        ring = [tuple(p[:2]) for p in e["ring"]]
        out = [(name, e.get("finish", "rubber"), colour, ring, f.z, f.z + 0.01)]
    tints, pitch = e.get("stripes", []), e.get("pitch", STRIPES)
    thin = min(0.015, 0.08 * pitch)
    for i in range(int(2 * w / pitch) if tints else 0):
        s, tint = -w + (i + 0.5) * pitch, tints[i % len(tints)]
        line = ("stripe_" + tint[1:], "rubber", tint)
        out.append(f.box(s - thin, s + thin, -deep, deep, 0.01, 0.013, *line))
    return out


def hall(f, e):
    """An auditorium (auditorium.py): `at` is the middle of its back wall."""
    return [
        (
            "hall_" + p["part"],
            p["kind"],
            p["colour"],
            f.ring(p["ring"]),
            f.z + p["z0"],
            f.z + p["z1"],
        )
        for p in auditorium.parts({"half_width": 8.3, "depth": 17.3, **e})
    ]


ONE = {  # side by side and one behind the other, when the plan gives no pitch
    "desk": (1.6, 2.2),
    "bench": (1.9, 1.6),
    "table": (3.2, 3.0),
}
KINDS = {
    "desk": desk,
    "table": table,
    "bench": bench,
    "chair": chair,
    "plant": office.plant,
    "files": office.files,
    "fridge": office.fridge,
    "printer": office.printer,
    "laptop": office.laptop,
    "office_desk": office.desk,
    "office_chair": office.office_chair,
    "partition": office.partition,
    "keyboard": office.keyboard,
    "mouse": office.mouse,
    "paper": office.paper,
    "mug": office.mug,
    "lamp": office.lamp,
    "mic_table": mic_table,
    "radio_desk": radio_desk,
    "sofa": sofa,
    "low_table": low_table,
    "cabinet": cabinet,
    "display": display,
    "panel": panel,
    "light": light,
    "lift_door": lift_door,
    "u_desk": u_desk,
    "rug": rug,
    **restroom.KINDS,
    **studio.KINDS,
}


def _boxes(entry, z):
    kind = entry["kind"]
    make = hall if kind == "auditorium" else KINDS.get(kind)
    if make is None:
        raise ValueError(
            f"unknown fitout kind {kind!r}; use one of {sorted([*KINDS, 'auditorium'])}"
        )
    base = Frame(entry.get("at", (0.0, 0.0)), entry.get("face", 0.0), z)
    n, m = entry.get("count", 1), entry.get("rows", 1)
    a, b = ONE.get(kind, (2.0, 2.0))
    a, b = entry.get("pitch", a), entry.get("row_pitch", b)
    return [
        x
        for j in range(m)
        for i in range(n)
        for x in make(base.moved((i - (n - 1) / 2) * a, (j - (m - 1) / 2) * b), entry)
    ]


def furnish(f):
    """The floor `f` with its `fitout` made into items; without one, `f` itself."""
    if not f.get("fitout"):
        return f
    z = f.get("top", f["floor"])
    made = {}
    for entry in f["fitout"]:
        for part, kind, colour, ring, z0, z1, *mesh in _boxes(entry, z):
            key = (part, kind, colour)
            boxes, shapes = made.setdefault(key, ([], {}))
            if mesh:  # a round or leaning piece (rounded.py)
                shapes[len(boxes)] = mesh[0]
            boxes.append(([tuple(p) for p in ring], z0, z1))
    items = []
    for (part, kind, colour), (boxes, shapes) in made.items():
        name = f"SW_{f['name']}_{part}_UNVERIFIED"
        if any(i["name"] == name for i in items):
            name = f"SW_{f['name']}_{part}_{colour[1:]}_UNVERIFIED"
        ring, z0, z1 = boxes[0]
        items.append(
            dict(name=name, ring=ring, z0=z0, z1=z1, kind=kind, colour=colour, boxes=boxes)
        )
        if shapes:
            items[-1]["shapes"] = shapes
    return dict(f, items=[*f.get("items", []), *items])
