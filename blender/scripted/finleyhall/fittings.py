"""What hangs on Finley Hall's walls: window coolers, louvres and vents, lamps, the name over the
door, conduits, the downspout, and the relief sculpture on the low block. Pure: a part is
(label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that looks out."""

import json
from pathlib import Path

from calciahall.louvres import grille, merged
from facade import blocks, lowroof
from facade.carved import Side, shell
from kassertheater.letters import plate

from . import bays, letters

WALLS = json.loads((Path(__file__).parent / "walls.json").read_text(encoding="utf-8"))
WALLS = WALLS["buildings"][0]
NORTH, SOUTH = Side(WALLS["high"]["u"][0], 0), Side(WALLS["low"]["u"][1], 180)
WEST, BLOCK = Side(WALLS["ends"]["west"][1], 90), Side(WALLS["block"]["wall"][1], 90)


def cooler(side, face, a, z, z1, out):
    """A window cooler: a case that stands `out` of the window at depth `face`, with a dark grille
    in its front and slots in its sides."""
    front, b = face - out, 0.035
    boxes = [side.box(a, (front, face + 0.02), (z, z1), "white")]
    lo, hi = sorted(a)
    grid = (lo + b, hi - b), (z + b, z1 - b)
    boxes += [side.box(grid[0], (front, front + 0.03), grid[1], None),
              side.box(grid[0], (front + 0.03, front + 0.06), grid[1], "dark")]  # fmt: skip
    n = round((z1 - z) / 0.045)
    for k in range(1, n):
        x = grid[1][0] + k * (grid[1][1] - grid[1][0]) / n
        boxes.append(
            side.box(grid[0], (front + 0.012, front + 0.05), (x - 0.01, x + 0.01), "white")
        )
    for k in range(3 if out > 0.3 else 0):
        x = z + 0.12 + 0.09 * k
        d = front + 0.06, front + 0.26
        for e in ((lo, lo + 0.015), (hi - 0.015, hi)):
            boxes.append(side.box(e, d, (x, x + 0.03), None))
    return shell(boxes)


def coolers(v):
    """The coolers of both fronts; one with a fifth number stands out that far."""
    out = []
    for side, key in ((NORTH, "north"), (SOUTH, "south")):
        for a, b, z0, z1, *deep in v[key]:
            face = WALLS[key]["d"]["frame"]
            out.append(cooler(side, face, (a, b), z0, z1, *(deep or [v["out"]])))
    return out


def vents(plan):
    """The white vents in the middle panels of every second bay on the north front."""
    v, n, out = plan["vent"], WALLS["north"], []
    (z0, z1), b = v["z"], v["bar"]
    d = n["d"]["panel"]
    for k, kinds in enumerate(n["kinds"]):
        if "v" not in kinds[1]:
            continue
        s0, s1 = (bays.places(n, k)[0] + c for c in v["s"])
        cols, rows = v["slots"]
        boxes = [NORTH.box((s0, s1), (d - v["out"], d + 0.01), (z0, z1), "white")]
        w, h = (s1 - s0 - b) / cols, (z1 - z0 - b) / rows
        for i in range(cols):
            for j in range(rows):
                hole = (s0 + b + i * w, s0 + (i + 1) * w), (z0 + b + j * h, z0 + (j + 1) * h)
                boxes.append(NORTH.box(hole[0], (d - v["out"], d - 0.014), hole[1], None))
        out.append(shell(boxes))
    return out


def louvres(plan):
    """The louvres in the windows' lowest panes, and the brown one in the west wall."""
    v, bar, out = plan["louvre"], WALLS["bar"], []
    for side, w in ((NORTH, WALLS["north"]), (SOUTH, WALLS["south"])):
        for k, kinds in enumerate(w["kinds"]):
            held = kinds if side is NORTH else kinds[::-1]
            for span, kind in zip(bays.lights(w, bar, k), held, strict=True):
                if "l" in kind:
                    z = bays.rows(w, bar)[kind.index("l")][0]
                    out.append(
                        grille(side.line, side.a(span), (w["d"]["panel"], z + v["high"][0]),
                               (0.0, 1.0), v["high"][1] - v["high"][0], v, "white")
                    )  # fmt: skip
    a, b, z0, z1 = WALLS["west"]["louvre"]
    out.append(grille(WEST.line, WEST.a((a, b)), (0.0, z0), (0.0, 1.0), z1 - z0, v, "board"))
    return out


def flood(side, face, a, z):
    """A flood lamp on an arm: a dark case that looks down, its glass before it."""
    lo, hi = a - 0.16, a + 0.16
    out = blocks.strip(
        [side.line.at(lo), side.line.at(hi)],
        [(-face - 0.02, z + 0.06), (0.16 - face, z), (0.24 - face, z + 0.12), (0.2 - face, z + 0.2),
         (-face + 0.05, z + 0.21)],
    )  # fmt: skip
    glass = blocks.strip(
        [side.line.at(lo + 0.03), side.line.at(hi - 0.03)],
        [(0.172 - face, z + 0.01), (0.195 - face, z + 0.005), (0.255 - face, z + 0.1),
         (0.235 - face, z + 0.112)],
    )  # fmt: skip
    arm = blocks.strip(
        [side.line.at(a - 0.06), side.line.at(a + 0.06)],
        [(-face - 0.03, z + 0.08), (0.04 - face, z + 0.08), (0.04 - face, z + 0.17),
         (-face - 0.03, z + 0.17)],
    )  # fmt: skip
    return {"dark": [*out, *arm], "lamp_glass": glass}


def lamps(plan):
    d, out = WALLS["south"]["d"]["pier"], []
    for s, z in plan["floods"]:
        a = SOUTH.sign * s
        out.append(flood(SOUTH, d, a, z))
        x = a + 0.12
        points = [(*SOUTH.line.at(x, d - 0.02), h) for h in (z + 0.07, z - 1.0)]
        skin, ends = lowroof.pipe(points, 0.015, 6)
        out.append({"round dark": skin, "dark": ends})
    v = plan["ornament"]  # a small brown mask on a pale plate
    s, (z0, z1), w = v["s"], v["z"], v["half"]
    plate = SOUTH.box((s - w, s + w), (d - 0.02, d + 0.01), (z0, z0 + 0.16), "white")
    head = SOUTH.box(
        (s - 0.8 * w, s + 0.8 * w), (d - 0.09, d + 0.01), (z0 + 0.12, z1 - 0.1), "bronze"
    )
    horns = SOUTH.box((s - 0.3 * w, s + 0.3 * w), (d - 0.05, d + 0.01), (z1 - 0.1, z1), "bronze")
    out.append(shell([plate, head, horns]))
    v = plan["west_lamp"]
    a = sum(BLOCK.a(v["u"])) / 2
    out.append(flood(BLOCK, 0.0, a, v["z"][0]))
    return out


def name(v, face):
    """Words as raised plates on a face of the north front: FINLEY HALL on the white board over
    the door, GALLERY on the glass of the slot."""
    rings, long = letters.rings(v["text"])
    (a0, a1), z = v["s"], tuple(v["z"])
    high = z[1] - z[0]
    gap = (a1 - a0 - long * high) / (len(rings) - 1)
    out = []
    for k, (held, x) in enumerate(rings):
        out += plate(NORTH.line, a0 + x * high + k * gap, z, held, (-face - 0.01, 0.015 - face))
    return out


def handles():
    """The bent pulls where the two leaves of the door meet."""
    v, out = WALLS["door"], []
    d, z = v["d"], (139.36, 139.53)
    for s in v["handles"]:
        points = [
            (s, d + 0.01, z[0]),
            (s, d - 0.06, z[0]),
            (s, d - 0.06, z[1]),
            (s, d + 0.01, z[1]),
        ]
        skin, ends = lowroof.pipe(points, 0.011, 6)
        out.append({"round dark": skin, "dark": ends})
    return out


def small(plan):
    """Conduits, the round vent, the reader and the sign at the posts, the east wall's boxes and
    downspout."""
    v, out, face = plan["conduits"], [], WALLS["ends"]["west"][1]
    (thin, thick), (z0, z1), top = v["radius"], v["z"], v["sleeve"]
    for u in v["u"]:
        for r, z in ((thin, (top - 0.02, z1)), (thick, (z0, top))):
            skin, ends = blocks.turned((face + 0.05, u), [(r, h) for h in z], 10)
            out.append({"round galvanised": skin, "galvanised": ends})
    r = plan["round_vent"]
    for key, radius, reach in (("galvanised", 1.0, 0.03), ("dark", 0.8, 0.045)):
        path = [(face + o, r["u"], r["z"]) for o in (-reach, reach)]
        skin, ends = lowroof.pipe(path, radius * r["radius"], 16)
        out.append({"round " + key: skin, key: ends})
    b = plan["reader"]
    out.append({"dark": blocks.box(b["s"], b["u"], b["z"])})
    for key in ("sign", "button"):
        b = plan[key]
        out.append({"dark": blocks.box(b["s"], b["u"], b["z"])})
    out += handles()
    for u0, u1, z0, z1 in plan["east_boxes"]:
        out.append({"dark": blocks.box((-0.09, 0.05), (u0, u1), (z0, z1))})
    d = plan["downspout"]
    half, u, (z0, z1) = d["wide"] / 2, d["u"], d["z"]
    out.append({"dark": blocks.box((-0.1, 0.05), (u - half, u + half), (z0, z1 + 0.02))})
    wide, h0, h1 = d["head"]
    ring = [(half + 0.01, h0), (wide, h1), (-wide, h1), (-half - 0.01, h0)]
    front = [(-0.17, u - x, z) for x, z in ring]
    back = [(0.034, u - x, z) for x, z in ring]
    rim = [[front[j - 1], back[j - 1], back[j], front[j]] for j in range(4)]
    out.append({"dark": [front, back[::-1], *rim]})
    return out


def sculpture(plan):
    """The relief in metal on the low block, as flat shapes one before the other."""
    out = {}
    for k, v in enumerate(plan["sculpture"]["shapes"]):
        near, far = v["out"]
        ring = [(BLOCK.sign * u, z) for u, z in v["ring"]]
        turn = sum(
            p[0] * q[1] - q[0] * p[1] for p, q in zip(ring, [*ring[1:], ring[0]], strict=True)
        )
        ring = ring if turn > 0 else ring[::-1]
        front = [(*BLOCK.line.at(a, -far), z) for a, z in ring]
        back = [(*BLOCK.line.at(a, -near + 0.02 + 0.014 * k), z) for a, z in ring]
        rim = [[back[j - 1], back[j], front[j], front[j - 1]] for j in range(len(ring))]
        out.setdefault(v["what"], []).extend([front, back[::-1], *rim])
    return out


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    held = {
        "_coolers": merged(*coolers(plan["coolers"])),
        "_vents_and_louvres": merged(*vents(plan), *louvres(plan)),
        "_lamps_pipes_boxes": merged(*lamps(plan), *small(plan)),
        "_letters": {
            "dark": name(plan["letters"], WALLS["door"]["sign"][2]),
            "white": name(plan["gallery"], WALLS["slot"]["glass"]),
        },
        "_sculpture_UNVERIFIED": sculpture(plan),
    }
    return [(label, list(made.items()), []) for label, made in held.items()]
