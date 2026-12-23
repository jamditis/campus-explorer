"""The west wing's two long walls: 27 bays of windows under a cream top storey with flat arches.

`x` is the hall's s on both walls, so the east wall's pieces are turned when they become its skin.
"""

from coleexterior.wingwall import layers
from facade.patchwork import Piece, box

from .panes import SASH, arched, columns, curve, rows, wedge
from .walls import foot, line, sill, slab


def bay(plan, i):
    """A bay's middle and the two ends of its stretch of wall."""
    b = plan["bays"]
    c, half = b["first"] + i * b["step"], b["step"] / 2
    last = i == b["count"] - 1
    return c, 0.0 if i == 0 else c - half, plan["s"][1] if last else c + half


def top(plan, i):
    """The cream storey of a bay: an upper field of stucco, a darker one below the joint, and the
    arched window. Its metal sill reaches down into the blocks under it."""
    w, (c, x0, x1) = plan["arched"], bay(plan, i)
    a0, a1, z = c - w["half"], c + w["half"], w["joint"]
    over = curve(c, w, [z])
    left, right = over[0], over[-1]
    upper = [p for p in over if p[1] >= z - 1e-6]
    low = plan["stucco"]["from"]
    out = [
        Piece([(x0, z), *upper, (x1, z), (x1, plan["top"]), (x0, plan["top"])], 0.0, "stucco"),
        Piece([(x0, low), (a0, low), left, upper[0], (x0, z)], 0.0, "low_stucco"),
        Piece([(a1, low), (x1, low), (x1, z), upper[-1], right], 0.0, "low_stucco"),
    ]
    return [*out, *arched(c, w)]


def _squares(plan, x0, x1):
    """What a stretch of wall has of the brown squares between the bays, (x0, x1, z0, z1)."""
    q, out = plan["squares"], []
    for i in q["after_bays"]:
        c = bay(plan, i)[2] + q["moved"].get(str(i), 0.0)
        a0, a1 = max(x0, c - q["wide"] / 2), min(x1, c + q["wide"] / 2)
        if a1 - a0 > 1e-6:
            out.append((a0, a1, *q["z"]))
    return out


def small(c, w):
    """A small window of two pairs of sashes side by side."""
    a, half = (c - w["half"], c + w["half"]), w["post"] / 2 - SASH["stile"]
    e, z = SASH["edge"], (w["bottom"], w["head"])
    wide = columns(a, e, [(c - half, c + half)])
    return rows(a, z, w["back"], wide, [("sash", z[0] + e, z[1] - e, w["meeting"], False)])


def middle(plan, i, low):
    """The brick of a bay from `low` to the stucco, with the windows and squares that lie there."""
    c, x0, x1 = bay(plan, i)
    arch, (b0, b1) = plan["arched"], plan["large_blocks"]
    a = c - arch["half"], c + arch["half"]
    out = [sill(*a, arch["sill"])]
    out += layers((x0, x1), (b0, b1), [(*a, arch["sill"][0], b1)], 0.0, "large")
    holes = []
    for w in plan["upper"]:
        if w["sill"][0] < low:
            continue
        a = c - w["half"], c + w["half"]
        holes.append((*a, w["sill"][0], w["head"]))
        out += [sill(*a, w["sill"]), *small(c, w)]
    if low >= b0:
        return out
    if low < plan["squares"]["z"][0]:
        holes += (found := _squares(plan, x0, x1))
        out += [Piece(box(*q), 0.0, "brown") for q in found]
    return out + layers((x0, x1), (low, b0), holes, 0.0, "brick")


def ground(plan, i, feet):
    """A bay's ground floor: brown base, piers and lintel band round a large window whose buff
    apron is a step further in. It returns the apron's place too, for its slope."""
    g, (c, x0, x1) = plan["ground"], bay(plan, i)
    a, apron = (c - g["half"], c + g["half"]), g["apron"]
    (z0, _), (lip, out), head = apron["slope"], apron["lip"], g["head"]
    holes = [(*a, z0, head)]
    pieces = layers((x0, x1), (foot(feet, x0, x1), plan["band"][1]), holes, 0.0, "brown")
    pieces += [
        Piece(box(*a, z0, lip), apron["back"], "buff"),
        Piece(box(*a, lip, apron["top"]), out, "buff"),
    ]
    e, half = SASH["edge"], g["post"] / 2 - SASH["stile"]
    wide = columns(a, e, [(c - half, c + half)])
    stack = [
        (
            "sash",
            g["frame_bottom"][1] - SASH["stile"],
            g["panel"][0] - SASH["rail"],
            g["meeting"],
            True,
        ),
        ("panel", *g["panel"], None, False),
    ]
    return pieces + rows(a, (apron["top"], head), g["back"], wide, stack), a


def _slopes(plan, bays, wall, turned=False):
    s = plan["ground"]["apron"]
    out = []
    for i in bays:
        c, h = bay(plan, i)[0], plan["ground"]["half"]
        a = wall.long - c if turned else c
        out += wedge(wall, a - h, a + h, (0.0, s["slope"][0]), (s["back"], s["slope"][1]))
    return [("buff", out)] if out else []


def front(plan):
    """The west front: all that photographs show, and the seven bays of its ground floor that stand
    behind trees."""
    wall, feet, doors = line("west"), plan["foot"]["west"], plan["entrance_bays"]
    bays, hidden = range(plan["bays"]["count"]), plan["hidden_bays"]
    pieces, behind = [], []
    for i in bays:
        low = plan["large_blocks"][0] if i in doors else plan["band"][1]
        pieces += top(plan, i) + middle(plan, i, low)
        if i not in doors:
            (behind if i in hidden else pieces).extend(ground(plan, i, feet)[0])
    seen = [i for i in bays if i not in doors and i not in hidden]
    return [
        ("_front", [*slab(wall, pieces), *_slopes(plan, seen, wall)], []),
        ("_front_ground_UNVERIFIED", [*slab(wall, behind), *_slopes(plan, hidden, wall)], []),
    ]


def back(plan):
    """The east wall: its two upper storeys over the low wing, and what stands beside that wing."""
    wall, feet, split = line("east"), plan["foot"]["east"], plan["east_wing"]["split"]
    count, (s0, s1) = plan["bays"]["count"], plan["east_wing"]["s"]
    upper = [p for i in range(count) for p in top(plan, i) + middle(plan, i, split)]
    made = [("_back", slab(wall, upper, True), [])]
    for label, bays in (
        ("_back_north_UNVERIFIED", [i for i in range(count) if bay(plan, i)[1] < s0]),
        ("_back_south_UNVERIFIED", [i for i in range(count) if bay(plan, i)[2] > s1]),
    ):
        pieces, whole = [], []
        for i in bays:
            c, x0, x1 = bay(plan, i)
            if s0 - 1.2 < c < s1 + 1.2:  # its window would stand in the low wing
                band = plan["band"][1]
                pieces += layers((x0, x1), (foot(feet, x0, x1), band), [], 0.0, "brown")
                pieces += layers((x0, x1), (band, split), [], 0.0, "brick")
                continue
            pieces += below(plan, i, split) + ground(plan, i, feet)[0]
            whole.append(i)
        made.append((label, [*slab(wall, pieces, True), *_slopes(plan, whole, wall, True)], []))
    return made


def below(plan, i, high):
    """The second floor of a bay, from the brown band up to `high`."""
    c, x0, x1 = bay(plan, i)
    w, low = plan["upper"][1], plan["band"][1]
    a = c - w["half"], c + w["half"]
    squares = _squares(plan, x0, x1)
    holes = [(*a, w["sill"][0], w["head"]), *squares]
    out = [sill(*a, w["sill"]), *small(c, w), *(Piece(box(*q), 0.0, "brown") for q in squares)]
    return out + layers((x0, x1), (low, high), holes, 0.0, "brick")


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...] in the hall's own frame (s, u, z)."""
    return [*front(plan), *back(plan)]
