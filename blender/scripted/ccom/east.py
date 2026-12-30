"""The College's east side on the service lane: three white walls and the two steps between them,
with tall dark red windows, small ones on the steps, one low window to the basement, bands of cast
stone, downspouts, lamps, a vent and a steel door. The numbers are in east.json. Pure."""

from facade.lines import Line
from facade.masonry import block

from . import walls
from .fittings import wedge_lamps


def holes(plan, wall):
    """The wall's windows: the tall ones, the small ones, the low one."""
    tall = [plan["tall"] | o for o in wall.get("tall", ())]
    low = [wall["low"] | {"bare": True}] if "low" in wall else []
    return [*tall, *wall.get("small", ()), *low]


def _door(wall):
    return [(*wall["door"]["a"], *wall["door"]["z"])] if "door" in wall else []


def _bands(plan, wall, line):
    """The string course, the band of cast stone with the sills on it, and the foot of the wall."""
    s, p, j = plan["string"], plan["plinth"], plan["joints"]
    ends, made = wall["bands"], holes(plan, wall)
    cut = [walls.sides(o) for o in made if o["foot"] < s["z"][0] < o["head"]]
    white = [r for a in walls.between(ends, cut) for r in block(line, a, (-s["out"], 0), s["z"])]
    stone = block(line, ends, (-p["out"], 0.0), p["z"])
    out, z = p["foot_out"], (plan["z"]["foot"] + 0.02, p["foot"])
    low = [o for o in made if o["foot"] < p["foot"]]
    gaps = [*(walls.sides(o) for o in low), *(d[:2] for d in _door(wall))]
    for a in walls.between(ends, gaps):
        stone += block(line, a, (-out, 0.0), z)
    for a, top in [
        *((walls.sides(o), o["foot"] - 0.05) for o in low),
        *((d[:2], d[2]) for d in _door(wall)),
    ]:
        stone += block(line, a, (-out, 0.0), (z[0], top))
    for o in made:
        deep, more = plan["windows"]["frame"]["front"] + 0.04, 0.12
        a0, a1 = walls.sides(o)
        stone += block(
            line, (a0 + 0.002, a1 - 0.002), (0.0, deep), (o["foot"] - 0.03, o["foot"] + 0.012)
        )
        stone += block(
            line,
            (a0 - more, a1 + more),
            (-plan["sill"], 0.0),
            (o["foot"] - 0.09, o["foot"] + 0.012),
        )
    seams = []
    for step, d, h in ((j["band"], p["out"], p["z"]), (j["foot"], out, (z[0], p["foot"]))):
        n = max(1, round((ends[1] - ends[0]) / step))
        for i in range(1, n):
            a = ends[0] + (ends[1] - ends[0]) * i / n
            if d == p["out"] or not any(g[0] - 0.1 < a < g[1] + 0.1 for g in gaps):
                seams += block(line, (a - j["wide"] / 2, a + j["wide"] / 2), (-d - 0.003, 0.0), h)
    for a in walls.between(ends, gaps):
        seams += block(line, a, (-out - 0.003, 0.0), (p["course"], p["course"] + j["wide"]))
    return [("wall", white), ("base", stone), ("seam", seams)]


def _middle(plan, wall, line):
    m, dark, pale = plan["middle"], [], []
    for o in wall.get("tall", ()):
        if o.get("middle"):
            a = o["at"] - o["half"] + 0.03, o["at"] + o["half"] - 0.03
            dark += block(line, a, m["d"], m["dark"])
            pale += block(line, a, m["d"], m["pale"])
    if "low" in wall:
        a0, a1 = walls.sides(wall["low"])
        pale += block(
            line,
            (a0 + 0.03, a1 - 0.03),
            plan["low_blind"],
            (wall["low"]["foot"], wall["low"]["head"]),
        )
    return [("flashing", dark), ("blind", pale)]


def _spouts(plan, wall, line):
    """The downspouts; their lower ends are wider pipes that stand in pale shoes."""
    n, p = plan["spouts"], plan["plinth"]
    foot, top = n["shoe"]
    made = walls.spouts(line, n | {"at": [[a, top] for a in wall["spouts"]]}, p)
    wide, off = n["low"] / 2, p["out"] + n["off"] + n["wide"] / 2
    low, shoe = [], []
    for a in wall["spouts"]:
        low += block(
            line, (a - wide, a + wide), (-off - wide, -off + wide), (top, p["z"][0] - 0.02)
        )
        shoe += block(
            line,
            (a - wide - 0.02, a + wide + 0.02),
            (-off - wide - 0.02, -off + wide + 0.02),
            (foot - 0.3, top),
        )
    return [*made, ("spout", low), ("shoe", shoe)]


def _steel_door(wall, line):
    """A plain steel door in its frame, with a sign, a handle and three hinges."""
    ((a0, a1, z0, z1),), e = _door(wall), 0.05
    frame = [r for a in ((a0, a0 + e), (a1 - e, a1)) for r in block(line, a, (0.02, 0.2), (z0, z1))]
    frame += block(line, (a0 + e, a1 - e), (0.02, 0.2), (z1 - e, z1))
    leaf = block(line, (a0 + e + 0.004, a1 - e - 0.004), (0.06, 0.11), (z0 + 0.01, z1 - e - 0.004))
    sign = block(line, (a0 + 0.27, a0 + 0.5), (0.04, 0.07), (z0 + 1.5, z0 + 1.9))
    metal = block(line, (a0 + 0.1, a0 + 0.22), (0.0, 0.07), (z0 + 0.98, z0 + 1.03))
    for z in (0.25, 1.05, 1.85):
        metal += block(line, (a1 - 0.075, a1 - 0.035), (0.0, 0.07), (z0 + z, z0 + z + 0.12))
    return [("door", frame + leaf), ("white", sign), ("zinc", metal)]


def _fittings(plan, wall, line):
    out = []
    if "lamps" in wall:
        out += wedge_lamps(line, wall["lamps"], plan["lamps"])
    if "hoods" in wall:
        for a, z in wall["hoods"]:
            hood = {"z": [z - 0.12, z + 0.13], "half": [0.17, 0.17], "out": 0.26}
            out += [("machine", wedge_lamps(line, [a], hood)[0][1])]
    for a, z in wall.get("alarms", ()):
        out.append(("alarm", block(line, (a - 0.07, a + 0.07), (-0.07, 0.0), (z - 0.08, z + 0.08))))
    for a0, a1, z0, z1 in wall.get("plates", ()):
        out.append(("white", block(line, (a0, a1), (-0.025, 0.0), (z0, z1))))
    if "door" in wall:
        out += _steel_door(wall, line)
    return out


def parts(plan):
    out, z = [], (plan["z"]["foot"], plan["z"]["top"])
    for wall in plan["walls"]:
        line, label = Line(wall["start"], wall["toward"]), wall["label"]
        made = holes(plan, wall)
        skin = walls.face(line, wall["a"], z, plan["thick"], made, plan["lintel"], _door(wall))
        out.append((label, skin + _bands(plan, wall, line), []))
        out.append((label + "_windows", walls.sashes(line, made, plan["windows"]), []))
        middle = [(key, faces) for key, faces in _middle(plan, wall, line) if faces]
        if middle:
            out.append((label + "_blinds_UNVERIFIED", middle, []))
        fittings = _fittings(plan, wall, line)
        if "spouts" in wall:
            fittings += _spouts(plan, wall, line)
        if fittings:
            out.append((label + "_fittings", fittings, []))
    return out
