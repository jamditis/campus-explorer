"""The names over the shops of Bloomfield Avenue from State Street to Municipal Plaza, the boards
on two roofs and the pancake house's sign on its blue posts, as seen in the street in December
2026. The shops themselves are the kit's, from their looks, or their own modules'; here is only what
stands on their fronts. `s` is a share of the front from its left end seen from the street, `z` is
over the building's floor.
UNVERIFIED: the sizes of letters and boards, how the boards on the roofs are turned."""

import math
from pathlib import Path

import broadstreet
import letters
import looks
import streetlines
from facade import Wall
from looks import paint

SERIF = "DejaVu Serif"
WHITE, BLACK, STEEL = "#f1efe8", "#26272a", "#4b4d4f"
WORDS = {  # building: [(text, s, z, height, colour, before the wall, face)]
    "1238417702": [("Pearl Nails", 0.5, 3.3, 0.26, "#33478f", 0.13, SERIF)],
    "1238417699": [
        ("SPARK COMPLETE AUTOCARE", 0.62, 4.3, 0.27, "#b3262a", 0.07, None),
        ("Save & Rave", 0.17, 3.95, 0.22, "#d9b45a", 0.14, SERIF),
        ("CONSIGNMENT SHOP", 0.17, 3.62, 0.17, "#d9b45a", 0.14, None),
    ],
    "1238417698": [
        ("Ultimate Vision", 0.1775, 3.6, 0.22, BLACK, 0.11, SERIF),
        ("STUDIO", 0.1775, 3.36, 0.14, "#a5402f", 0.11, None),
        ("Bloomfield", 0.8225, 3.6, 0.22, BLACK, 0.11, SERIF),
        ("WAX & SKIN CARE CENTER", 0.8225, 3.36, 0.14, BLACK, 0.11, None),
    ],
    "1238417687": [("GOLDEN HARVEST", 0.46, 3.98, 0.34, "#7f7a55", 0.17, SERIF)],
    "1238417686": [("NEW CENTURY TAX", 0.33, 4.3, 0.3, "#2d2c2a", 0.05, SERIF)],
    "1238417685": [
        ("GYRO KING", 0.1, 2.95, 0.42, "#cbd05a", 0.14, SERIF),
        ("Nails", 0.5, 2.98, 0.3, "#a3342f", 0.14, SERIF),
        ("BLOOMFIELD", 0.9, 3.3, 0.22, "#d8dcd2", 0.2, SERIF),
        ("PHARMACY", 0.9, 2.92, 0.28, "#d8dcd2", 0.2, SERIF),
    ],
    "786603418": [("Six Points Pub", 0.5, 3.55, 0.42, WHITE, 0.16, SERIF)],
    "786603420": [
        ("easy", 0.3, 5.45, 0.55, "#a83a68", 0.06, None),
        ("pickins", 0.3, 4.7, 0.55, "#a83a68", 0.06, None),
    ],
    "786603422": [
        ("BLOOMFIELD", 0.235, 3.48, 0.27, "#b8487a", 0.15, SERIF),
        ("SMOKE & CONVENIENCE", 0.235, 3.2, 0.17, "#2b3566", 0.15, None),
        ("boost", 0.75, 3.72, 0.42, WHITE, 0.98, None),
        ("mobile", 0.75, 3.4, 0.22, WHITE, 0.98, None),
    ],
    "786603424": [
        ("THE PUBLIC GARDEN", 0.36, 6.6, 0.42, "#6d7073", 0.06, None),
        ("DISPENSARY", 0.36, 6.05, 0.24, "#6d7073", 0.06, None),
    ],
}
BOARDS = {  # building: [(s, z, width, height, colour, before the wall)]
    "1238417702": [(0.11, 3.2, 2.0, 0.5, WHITE, 0.1), (0.5, 3.2, 2.4, 0.46, WHITE, 0.1)],
    "1238417699": [(0.17, 3.5, 3.4, 0.8, BLACK, 0.11)],
    "1238417685": [(0.9, 2.82, 4.9, 0.95, "#3a4a42", 0.17)],
    "786603422": [(0.75, 3.28, 2.5, 1.0, BLACK, 0.95)],
    "786603423": [(0.22, 4.1, 1.5, 0.42, "#dfe6ee", 0.08), (0.74, 4.25, 2.1, 0.62, WHITE, 0.08)],
}
CLOTH = {  # words on awnings: (text, s, height, colour, foot, head), each (z, before the wall)
    "1238417697": [("Rainbow", 0.5, 0.5, WHITE, (2.68, 1.18), (3.16, 0.95)),
                   ("BEAUTY SALON", 0.5, 0.18, WHITE, (2.36, 1.26), (2.56, 1.21))],
    "786595792": [("DOLLAR", 0.3366, 0.36, "#6d6840", (3.2, 1.1), (3.54, 0.98)),
                  ("GENERAL", 0.5567, 0.36, "#6d6840", (3.2, 1.1), (3.54, 0.98))],
    "786603419": [("Jewelry", 0.61, 0.5, WHITE, (2.68, 0.63), (3.12, 0.34))],
    "1238417684": [("Carvel", 0.9, 0.42, WHITE, (2.65, 0.88), (3.0, 0.5)),
                   ("4 SEASONS NAILS", 0.7, 0.28, WHITE, (2.68, 0.85), (2.92, 0.59)),
                   ("CROWN FRIED CHICKEN", 0.465, 0.26, WHITE, (2.68, 0.85), (2.9, 0.61)),
        ("total wireless", 0.135, 0.34, WHITE, (2.68, 0.85), (2.97, 0.54))],
}  # fmt: skip


def front(m, b, known, road):
    """The wall to the street from end to end, whatever pieces the plan has it in."""
    import build as kit  # here: the kit loads this module while it starts itself

    x, y = kit.heading(b, known, road)
    ring = [q[:2] for q in b["body"][0][0]]
    u = (-y, x)  # along the wall, from its left end
    far = max(q[0] * x + q[1] * y for q in ring)
    near = [q for q in ring if q[0] * x + q[1] * y > far - 1.2]
    lo, hi = (f(q[0] * u[0] + q[1] * u[1] for q in near) for f in (min, max))
    a, c = ((u[0] * s + x * far, u[1] * s + y * far) for s in (lo, hi))
    return Wall(m, a, c, {})


def ink(w, colour):
    w.mats[colour] = paint(colour, "metal")
    return colour


def names(m, p, b, known):
    w, z = front(m, b, known, p.shape("road")), b["low"]
    for s, up, wide, high, colour, out in BOARDS.get(b["id"], ()):
        w.slab(s * w.len - wide / 2, s * w.len + wide / 2, z + up, z + up + high, out,
               ink(w, colour), back=max(out - 0.1, 0.0))  # fmt: skip
    for text, s, up, high, colour, out, face in WORDS.get(b["id"], ()):
        font = {"face": face} if face else {}
        letters.write(w, text, high, s * w.len, z + up, ink(w, colour), out + 0.03, **font)
    for text, s, high, colour, foot, head in CLOTH.get(b["id"], ()):
        broadstreet.lettered(w, text, high, s * w.len, (z + foot[0], foot[1]),
                             (z + head[0], head[1]), ink(w, colour), face=SERIF)  # fmt: skip


def hoarding(m, c, way, wide, z, foot, high, colour, words=()):
    """A board on a roof, its face to `way`, on three posts with struts behind it."""
    u = (-way[1], way[0])
    a, e = ((c[0] + u[0] * k, c[1] + u[1] * k) for k in (-wide / 2, wide / 2))
    w = Wall(m, a, e, {})
    steel, edge = ink(w, STEEL), ink(w, "#8f9496")
    for s in (0.3, wide / 2, wide - 0.3):
        w.slab(s - 0.05, s + 0.05, z - 0.3, z + foot + high - 0.2, -0.14, steel, back=-0.24)
        x, y, _ = w.at(s, 0, -1.7)
        m.box((x, y), way, (0.05, 0.05), z - 0.3, z + 1.0, w.mats[steel])
        line = [
            w.at(s, z + 0.9, -1.7),
            w.at(s, z + 1.04, -1.7),
            w.at(s, z + foot + high * 0.7, -0.24),
            w.at(s, z + foot + high * 0.7 - 0.14, -0.24),
        ]
        m.poly(line, w.mats[steel])  # fmt: skip
        m.poly(line[::-1], w.mats[steel])
    w.slab(0, wide, z + foot, z + foot + high, 0.0, edge, back=-0.16)
    w.flat(0.1, wide - 0.1, z + foot + 0.1, z + foot + high - 0.1, ink(w, colour), 0.03)
    for text, s, up, tall, tint, face in words:
        letters.write(w, text, tall, s * wide, z + foot + up, ink(w, tint), 0.06, face=face)
    return w


def turned(w, degrees):
    """The way that the front looks, turned to its left hand."""
    (x, y, _), (x1, y1, _) = w.at(0, 0), w.at(0, 0, 1)
    t, n = math.radians(degrees), (x1 - x, y1 - y)
    return n[0] * math.cos(t) + n[1] * math.sin(t), n[1] * math.cos(t) - n[0] * math.sin(t)


def murdoch(m, p, b, known):
    """The board of the shoe shop with three green discs, to those who come down the avenue."""
    w, top = front(m, b, known, p.shape("road")), max(t for _, t in b["body"]) - 0.6
    words = (("MURDOCH", 0.5, 1.7, 0.3, "#6f787c", SERIF),)
    v = hoarding(m, w.at(2.6, 0, -2.4)[:2], turned(w, 62), 2.9, top, 1.0, 2.5, "#e6e8e4", words)
    for k in (-1, 0, 1):
        ring = [math.tau * i / 14 for i in range(14)]
        for r, colour, out in ((0.3, "#4f9a3f", 0.06), (0.16, "#e6e8e4", 0.09)):
            c = 1.45 + 0.82 * k + (0.08 if r < 0.3 else 0)
            m.poly([v.at(c + r * math.cos(i), top + 1.85 + r * math.sin(i), out) for i in ring],
                   v.mats[ink(v, colour)])  # fmt: skip


def shoes(m, p, b, known):
    """The old shoe shop's board on the roof, to those who come down the avenue."""
    w, top = front(m, b, known, p.shape("road")), max(t for _, t in b["body"]) - 0.4
    words = (("Economy", 0.24, 1.2, 0.36, BLACK, SERIF), ("Shoes", 0.24, 0.68, 0.36, BLACK, SERIF),
             ("SNEAKER", 0.75, 1.3, 0.3, "#8a5a5c", "DejaVu Sans"),
             ("WORLD", 0.75, 0.75, 0.3, "#8a5a5c", "DejaVu Sans"),
             ("ACTIVEWEAR", 0.7, 0.2, 0.26, BLACK, "DejaVu Sans"))  # fmt: skip
    hoarding(m, w.at(3.0, 0, -3.6)[:2], turned(w, 50), 5.4, top, 1.15, 1.95, "#c9ccca", words)


def pancakes(m, p, *_):
    """The blue board between two rails on a blue post, by the drive."""
    street = streetlines.Way("Bloomfield Avenue")
    (x, y), (_, way) = street.at(102.5, 11.7), street.frame(102.5)
    z = p.z(x, y)
    u, blue = (-way[1], way[0]), "#4f86c0"
    v = Wall(m, (x - u[0] * 1.6, y - u[1] * 1.6), (x + u[0] * 1.6, y + u[1] * 1.6), {})
    ink(v, blue)
    v.slab(2.3, 2.6, z - 0.2, z + 5.9, 0.14, blue, back=-0.14)
    for up in (2.55, 5.25):
        v.slab(0.3, 3.6, z + up, z + up + 0.18, 0.09, blue, back=-0.09)
    v.slab(-0.1, 2.3, z + 2.95, z + 4.95, 0.08, ink(v, "#2f69ad"), back=-0.08)
    letters.write(v, "IHOP", 0.6, 1.1, z + 3.95, ink(v, WHITE), 0.11)
    arc = [math.pi * (1.15 + 0.7 * k / 8) for k in range(9)]
    for t, q in zip(arc, arc[1:], strict=False):  # the red smile under the letters
        v.m.poly([v.at(1.35 + r * math.cos(s), z + 4.45 + r * math.sin(s), 0.11)
                  for r, s in ((0.98, t), (0.98, q), (0.88, q), (0.88, t))],
                 v.mats[ink(v, "#c9403a")])  # fmt: skip


MORE = {"1238417701": murdoch, "786603406": shoes, "1238387562": pancakes}


def plant(m, p):
    """Signs on the buildings of the squares that are built; how many buildings."""
    n, table = 0, looks.table(Path(__file__).parent)
    for b in p.d["buildings"]:
        key = b["id"]
        if key not in WORDS and key not in BOARDS and key not in CLOTH and key not in MORE:
            continue
        with m.inferred():
            names(m, p, b, table[key])
            if key in MORE:
                MORE[key](m, p, b, table[key])
        n += 1
    return n
