"""Memorial Auditorium behind Life Hall: walls of tan brick with flat roofs. The auditorium with its
bulging west wall, the glass lobby before it, the stage tower and the low part round that with its
wall of windows to the east. Pure."""

from facade import blocks, relief
from facade.masonry import block as box_on
from facade.relief import Patch

from . import halls


def _named(skin, frame):
    """The kit calls a window's frame maroon; here it has its own material."""
    return {{"maroon": frame}.get(key, key): faces for key, faces in skin.items()}


def _doors(n, low, back, deep):
    """The patches of a run of glass door leaves side by side."""
    out, e = [], n["stile"]
    for i in range(n["count"]):
        a0 = n["a"] + i * n["wide"]
        ends = (a0 + e, a0 + n["wide"] - e)
        out.append(Patch(*ends, n["foot"], n["rail"][0], back + deep, "glass"))
        out.append(Patch(*ends, n["rail"][1], n["head"], back + deep, "glass"))
        if i:
            half = n["gap"] / 2
            out.append(Patch(a0 - half, a0 + half, low["z"][0], low["head"], back + 0.03, "joint"))
    return out


def _front(n):
    """The lobby's glass front: high lights over the canopy, doors and side lights under it."""
    (a0, a1), back, deep, high, low = n["a"], n["back"], n["glass"], n["high"], n["low"]
    out = [Patch(a0, a1, *high["z"], back, "maroon"), Patch(a0, a1, *low["z"], back, "maroon")]
    step, z = (a1 - a0) / high["lights"], (high["z"][0] + high["rim"], high["z"][1] - high["rim"])
    for i in range(high["lights"]):
        ends = (a0 + i * step + high["bar"] / 2, a0 + (i + 1) * step - high["bar"] / 2)
        out.append(Patch(*ends, *z, back + deep, "glass"))
    doors, bar = low["doors"], low["bar"]
    d0, d1 = doors["a"], doors["a"] + doors["count"] * doors["wide"]
    for ends in ((a0 + bar, d0 - bar), (d1 + bar, a1 - bar)):
        out.append(Patch(*ends, low["foot"], low["rail"][0], back + deep, "glass"))
        out.append(Patch(*ends, low["rail"][1], low["head"], back + deep, "glass"))
    return out + _doors(doors, low, back, deep)


def _lobby(n):
    ring = [tuple(p) for p in n["ring"]]
    line, long = blocks.side(ring, 0)
    skins = {0: _named(relief.skin(line, (0.0, long), n["z"], _front(n["front"])), "silver")}
    block = {"ring": ring, "z": n["z"], "wall": "brick", "top": "white"}
    out = halls.shell(block, skins)
    c, doors = n["canopy"], n["front"]["low"]["doors"]
    out.append(("canopy", blocks.box(c["s"], c["u"], c["z"])))
    (d0, z0), (d1, z1), (d2, z2) = n["fascia"]
    band = [(-0.05, z0), (d0, z0), (d0, z1), (d1, z1), (d2, z2), (-0.4, z2), (-0.4, z2 - 0.04)]
    band.append((-0.05, z2 - 0.04))
    path = [(ring[0][0], 28.6), ring[0], (ring[1][0] - 0.01, ring[1][1])]
    out.append(("canopy", blocks.strip(path, band)))
    pulls, (p0, p1), back = [], doors["pull"]["half"], n["front"]["back"]
    for i in range(1, doors["count"], 2):
        at, depth = doors["a"] + i * doors["wide"], (back - doors["pull"]["out"], back + 0.01)
        for ends in ((at - p1, at - p0), (at + p0, at + p1)):
            pulls += box_on(line, ends, depth, doors["pull"]["z"])
    out.append(("lamp", pulls))
    f = n["fire_box"]
    out.append(("alarm", box_on(line, f["a"], (-f["out"], 0.01), f["z"])))
    return out


def _east(n, line, long, z):
    """The wall of windows to the east: lights and dark panels between thin posts, over a plinth."""
    c = n["curtain"]
    (a0, a1), k = c["a"], c["lights"]
    out = [Patch(a0, a1, *n["plinth"], -0.03, "stone"), Patch(a0, a1, *c["z"], c["back"], "maroon")]
    step, half = (a1 - a0) / k, c["bar"] / 2
    for what, z0, z1 in c["rows"]:
        for i in range(k):
            ends = (a0 + i * step + half, a0 + (i + 1) * step - half)
            out.append(Patch(*ends, z0, z1, c["back"] + c["glass"], what))
    for s0, s1, z0, z1 in n["slits"]:
        out += relief.window((s0, s1), (z0, z1), c["back"], 0.04)
    return _named(relief.skin(line, (0.0, long), z, out), "silver")


def _north(n, line, long, z):
    """The side doors of the auditorium: one at the head of a stair, and a pair with side lights."""
    door, wide, back = n["plain_door"], n["doors"], n["back"]
    middle = sum(door["a"]) / 2
    out = [Patch(*door["a"], *door["z"], back, "panel")]
    out.append(Patch(middle - 0.008, middle + 0.008, *door["z"], back + 0.03, "joint"))
    out.append(Patch(*wide["a"], *wide["z"], back, "maroon"))
    for a0, a1 in wide["bays"]:
        bars = ((a0 + a1) / 2,)
        out += relief.window((a0, a1), (wide["z"][0] + 0.02, wide["z"][1] - 0.1), back, 0.09, bars)
    return _named(relief.skin(line, (0.0, long), z, out), "silver")


def _stair(n, line):
    """A landing and steps straight down from it, as one body."""
    ring, d = [(0.0, n["foot"]), (0.0, n["top"]), (-n["deep"], n["top"])], n["deep"]
    for i in range(1, n["steps"] + 1):
        z = n["top"] - i * n["rise"]
        ring += [(-d, z), (-d - n["going"], z)]
        d += n["going"]
    ring.append((-d, n["foot"]))
    rows = [[(*line.at(a, d), z) for d, z in ring] for a in n["a"]]
    k = len(ring)
    sides = [[rows[0][i], rows[1][i], rows[1][(i + 1) % k], rows[0][(i + 1) % k]] for i in range(k)]
    return [("stone", [*[r[::-1] for r in sides], rows[0][::-1], rows[1]])]


def _edges(plan):
    out = []
    for n in plan["edges"]:
        paths = [n["path"]] if "path" in n else []
        if "block" in n:
            ring = halls.outline(plan["blocks"][n["block"]])
            paths = [[ring[i % len(ring)] for i in range(i0, i1 + 1)] for i0, i1 in n["keep"]]
        for b in n.get("bands", ()):
            (d0, d1), (z0, z1) = b["d"], b["z"]
            ring = [(d0, z0), (d1, z0), (d1, z1), (d0, z1)]
            out += [(b["what"], blocks.strip([tuple(p) for p in way], ring)) for way in paths]
        if "bands" in n:
            continue
        edge = {"in": n["in"], "high": n["high"], "what": n["what"], "paths": paths}
        out += halls.edges({"z": (0, n["top"]), "edge": edge})
    return out


def _roof_door(plan):
    """The door from the stage out on the auditorium's roof, and the sheet metal hood beside it."""
    n, strip = plan["roof_door"], plan["blocks"][1]
    door, hood = n["door"], n["hood"]
    line, _ = blocks.side([tuple(p) for p in strip["ring"]], 1)
    (a0, a1), (z0, z1), e = door["a"], door["z"], door["frame"]
    frame = box_on(line, (a0 - e, a1 + e), (-0.05, 0.02), (z0, z1 + e))
    leaf = box_on(line, (a0, a1), (-0.07, 0.0), (z0, z1))
    rows = [[(s, u, z) for s, z in hood["outline"]] for u in hood["u"]]
    k = len(rows[0])
    skin = [[rows[0][i], rows[1][i], rows[1][(i + 1) % k], rows[0][(i + 1) % k]] for i in range(k)]
    caps = [rows[0], rows[1][::-1]]
    return [("canopy", frame), ("panel", leaf), ("zinc", [*skin, *caps])]


def _side_apart(made, line):
    """(A block's faces without the side on the line, that side)."""

    def on(ring):
        return all(abs(line.reach(p[:2])[1]) < 1e-6 for p in ring)

    rest = [(key, [r for r in faces if not on(r)]) for key, faces in made]
    side = [(key, [r for r in faces if on(r)]) for key, faces in made]
    return rest, [(key, faces) for key, faces in side if faces]


def parts(plan):
    out = []
    for block in plan["blocks"]:
        ring, skins = halls.outline(block), {}
        if block["label"] == "_annex":
            skins[2] = _east(plan["east"], *blocks.side(ring, 2), block["z"])
        if block["label"] == "_auditorium":
            k = len(ring) - 1
            north = blocks.side(ring, k)
            skins[k] = _north(plan["north"], *north, block["z"])
        made = halls.shell(block, skins)
        if block["label"] == "_annex":
            made, south = _side_apart(made, blocks.side(ring, 1)[0])
            out.append(("_annex_south_UNVERIFIED", south, []))
        out.append((block["label"], made, []))
    out.append(("_lobby", _lobby(plan["lobby"]), []))
    out.append(("_edges", _edges(plan), []))
    out.append(("_roof_door", _roof_door(plan), []))
    return [*out, ("_stair_UNVERIFIED", _stair(plan["stair_UNVERIFIED"], north[0]), [])]
