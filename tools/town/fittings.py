"""What hangs on the walls and the roofs of a building where its look says so: iron fire escapes,
iron balconies, quoins, boards on a bracket, awnings over several shops, solar panels. Pure: no
shapely (tests/py/test_town_fittings.py).

`draw` serves houses and flat fronts alike: `on(side, at, floor)` gives the wall that one sees at a
share of a side, as (facade.Wall, metres along it), or None."""

import math

import fronts
import letters
import roofparts
from facade import Wall
from looks import material, paint

ON_WALLS = ("escapes", "balconies", "quoins", "blades", "awnings", "stacks", "flues")


def draw(look, here, on, low, levels, top, unsure, detail):
    """`here`: the sides to draw; `levels`: the floors' heights over `low`; `top`: where the walls
    end; `unsure`: the keys whose source is missing."""
    for key in ON_WALLS:
        for q in look.get(key, []):
            for name in [q.get("side", "front")] if key != "quoins" else q.get("sides", here):
                if name in here:
                    with on.mesh.inferred(lambda mat, key=key: key in unsure):
                        ONE[key](q, name, on, low, levels, top, detail)


def painted(w, **colours):
    return Wall(w.m, w.at(0, 0)[:2], w.at(w.len, 0)[:2], w.mats | colours)


def escape(q, name, on, low, levels, top, detail):
    """An iron fire escape: a landing under the windows of each of `floors` (without it all but the
    first), rails, a steep stair between two, a ladder under the lowest. `first`: one more landing
    so many metres over the ground."""
    floors = [f for f in q.get("floors", range(2, len(levels) + 1)) if f <= len(levels)]
    spot = on(name, q.get("at", 0.5), max(floors, default=1))
    heights = [low + levels[f - 1] + 0.45 for f in floors]
    heights = [*([low + q["first"]] if "first" in q else []), *heights]
    if not spot or not heights:
        return
    w = painted(spot[0], iron=paint(q.get("color", "#26282a"), "metal"))
    half, deep = min(q.get("wide", 4.4), w.len) / 2, q.get("deep", 1.1)
    s = min(max(spot[1], half), w.len - half)
    a, b = s - half, s + half
    for k, z in enumerate(heights):
        landing(w, a, b, z, deep, 0.4 if detail > 1 else 1.2)
        if k:
            stair(w, b - 0.3, a + 0.9, heights[k - 1] + 0.07, z, deep)
    for t in (a + 0.3, a + 0.7):  # the ladder, drawn up out of reach
        w.slab(t, t + 0.04, max(low + 2.4, heights[0] - 2.4), heights[0], deep - 0.1, "iron",
               back=deep - 0.14)  # fmt: skip


def landing(w, a, b, z, deep, step, floor=None):
    """A floor out from the wall with a rail round it, a bar about every `step` metres."""
    w.slab(a, b, z, z + (0.16 if floor else 0.07), deep, floor or "iron")
    for h in (0.5, 0.95):
        w.slab(a, b, z + h, z + h + 0.04, deep, "iron", back=deep - 0.04)
        for t in (a, b - 0.04):
            w.slab(t, t + 0.04, z + h, z + h + 0.04, deep, "iron")
    for wide, at in ((b - a, None), (deep, a), (deep, b - 0.03)):
        bars = max(2, round(wide / step)) if at is None else max(1, round(wide / step))
        for i in range(bars + 1) if at is None else range(1, bars):
            t, o = (a + (wide - 0.03) * i / bars, deep) if at is None else (at, deep * i / bars)
            w.slab(t, t + 0.03, z, z + 0.95, o, "iron", back=o - 0.03)


def balcony(q, name, on, low, levels, top, detail):
    """Balconies one over another: `at`, `wide`, `deep`, on each of `floors` (without it all but the
    first), of iron in `color`; `floor`: [kind, colour] of a thicker floor."""
    for f in [f for f in q.get("floors", range(2, len(levels) + 1)) if f <= len(levels)]:
        spot = on(name, q.get("at", 0.5), f)
        if not spot:
            continue
        floor = {"floor": material(*q["floor"])} if "floor" in q else {}
        w = painted(spot[0], iron=paint(q.get("color", "#26282a"), "metal"), **floor)
        half = min(q.get("wide", 2.2), w.len) / 2
        s = min(max(spot[1], half), w.len - half)
        landing(w, s - half, s + half, low + levels[f - 1] - 0.12, q.get("deep", 0.9),
                0.14 if detail > 1 else 0.7, "floor" if floor else None)  # fmt: skip


def stair(w, s0, s1, low, high, deep):
    for o in (0.45 * deep, 0.86 * deep):
        line = [w.at(s0, low, o), w.at(s1, high, o), w.at(s1, high + 0.18, o),
                w.at(s0, low + 0.18, o)]  # fmt: skip
        w.m.poly(line, w.mats["iron"])
        w.m.poly(line[::-1], w.mats["iron"])
    for i in range(1, 10):
        s, z = s0 + (s1 - s0) * i / 10, low + (high - low) * i / 10 + 0.08
        w.slab(s - 0.1, s + 0.1, z, z + 0.03, 0.86 * deep, "iron", back=0.45 * deep)


def quoins(q, name, on, low, levels, top, detail):
    """Corner stones, long and short by turns: `at` the corners (shares of a side, both ends without
    it), `color`, `high` of a stone, `from` and `to` (metres over the ground)."""
    for at in q.get("at", (0, 1)):
        spot = on(name, at, 1)
        if not spot:
            continue
        w = painted(spot[0], quoin=paint(q.get("color", "#b9b3a6"), q.get("mat")))
        end = spot[1] > w.len - 0.3 and at > 0
        s, way = (w.len, -1) if end else (spot[1] if spot[1] > 0.3 else 0.0, 1)
        z0, z1 = low + q.get("from", 0.0), low + q["to"] if "to" in q else top
        n = max(1, round((z1 - z0) / q.get("high", 0.32)))
        step = (z1 - z0) / n
        for k in range(n if detail else 0):  # round a corner a long one meets a short one
            t = s + way * (0.5 if (k % 2 == 0) is end else 0.3)
            z = z0 + step * k
            w.slab(min(s, t), max(s, t), z + 0.012, z + step - 0.012, 0.035, "quoin")


def blade(q, name, on, low, levels, top, detail):
    """A board that stands out from the wall, with words on both faces: `at`, `z` (its foot),
    `wide`, `high`, `color`, `ink`, `text` (a line or a list of lines)."""
    spot = on(name, q.get("at", 0.5), 1)
    if not spot:
        return
    w, s = spot
    mats = w.mats | {"sign": paint(q.get("color", "#26282a"), "metal"),
                     "ink": paint(q.get("ink", "#f2f0ea"), "metal"),
                     "iron": paint("#26282a", "metal")}  # fmt: skip
    wide, high, gap = q.get("wide", 0.9), q.get("high", 0.7), 0.15
    z, near, far = low + q.get("z", 2.9), w.at(s, 0, gap)[:2], w.at(s, 0, gap + wide)[:2]
    arm = Wall(w.m, w.at(0, 0)[:2], w.at(w.len, 0)[:2], mats)
    arm.slab(s - 0.02, s + 0.02, z + high + 0.04, z + high + 0.08, gap + wide, "iron")
    for t in (gap + 0.1 * wide, gap + 0.9 * wide):
        arm.slab(s - 0.01, s + 0.01, z + high, z + high + 0.05, t + 0.02, "iron", back=t)
    lines = [q["text"]] if isinstance(q.get("text"), str) else q.get("text", [])
    for face in (Wall(w.m, near, far, mats), Wall(w.m, far, near, mats)):
        face.slab(0, wide, z, z + high, 0.03, "sign")
        for k, text in enumerate(lines if detail else []):
            each = high / len(lines)
            tall = min(each * 0.6, wide * 0.86 / max(letters.word(text, 1.0)[1], 0.1))
            foot = z + high - each * (k + 0.5) - tall / 2
            letters.write(face, text, tall, wide / 2, foot, "ink", 0.04)


def awning(q, name, on, low, levels, top, detail):
    """One awning `from` ... `to` of a side, over several shops: as a shop's own (fronts.shade), its
    upper edge at `z` metres over the ground, `out` metres before the wall (on the front of a
    closed porch)."""
    a, b = q.get("from", 0), q.get("to", 1)
    spot = on(name, (a + b) / 2, 1)
    if not spot:
        return
    w, s = spot
    half = (b - a) * on.long(name) / 2
    a, b = max(s - half, 0.0), min(s + half, w.len)
    f = Wall(w.m, *(w.at(t, 0, q.get("out", 0.0))[:2] for t in (a, b)), w.mats)
    fronts.shade(f, {k: v for k, v in q.items() if k not in ("from", "to")}, low, low + 3.1, 0.0)


ONE = {"escapes": escape, "balconies": balcony, "quoins": quoins, "blades": blade,
       "awnings": awning, "stacks": roofparts.stack, "flues": roofparts.flue}  # fmt: skip


def solar(house, q):
    """Panels on the slope over a side: `at` the middle of the field, `up` metres from the eaves to
    its lower edge, `cols` and `rows` of panels that stand upright."""
    s = house.side_named(q.get("side", "front"))
    lo, hi = house.extent[s]
    t = lo + (hi - lo) * q.get("at", 0.5)
    p, sign = house.owner(s, t, 1), house.sign(s)
    edge, way = house.face_of(p, s), 1 if s in "sw" else -1
    run, mat = q.get("up", 0.6), ("metal", "trim_161c28", "#161c28")
    wide, high, n = 1.02, 1.7, q.get("cols", 4)
    for _ in range(q.get("rows", 2)):
        slope = (p.climb(run + 0.1) - p.climb(run)) / 0.1
        far = run + high / math.hypot(1, slope)
        z0, z1 = (p.low + p.climb(run) + 0.12, p.low + p.climb(run) + 0.12 + slope * (far - run))
        for k in range(n):
            a = t + (k - n / 2) * wide + 0.02
            line = [(a, run, z0), (a + wide - 0.04, run, z0), (a + wide - 0.04, far, z1),
                    (a, far, z1)]  # fmt: skip
            at = [(sign * e, edge + way * r) for e, r, _ in line]
            pts = [(*(c if s in "sn" else c[::-1]), z)
                   for c, (_, _, z) in zip(at, line, strict=True)]  # fmt: skip
            house.m.poly([house.pt(*c) for c in pts], mat)
        run = far + 0.04
