"""CarParc Diem's four fronts of white precast concrete. A front is a row of bays between piers, and
every bay is one of four kinds: an open one (small openings on top, an arch, long slots), a wide
open one whose arch has a level piece, a blank one with a blind arch, and a plain one with slots
only, on the west. The bays' heights stand once in fronts.json; a side gives their places.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out. Places along a side are s or u of the deck's own frame.
"""

from facade import blocks, clip, corners, plates, seams, strata
from facade.carved import Side
from facade.patchwork import box, skin


def side(plan, name):
    """A side's numbers with its wall line."""
    n = plan["sides"][name]
    return {**n, "name": name, "on": Side(n["face"], n["heading"])}


def spread(ends, count, between):
    """`count` equal openings between two ends, `between` apart."""
    wide = (ends[1] - ends[0] - (count - 1) * between) / count
    return [
        (ends[0] + k * (wide + between), ends[0] + k * (wide + between) + wide)
        for k in range(count)
    ]


def edges(plan, n, bay):
    """The places of the two piers' edges beside a bay."""
    wall = plan["wall"]
    half = [wall["joint_pier" if c == n.get("joint") else "pier"] for c in bay["at"]]
    return bay["at"][0] + half[0], bay["at"][1] - half[1]


def seen(bay, ends):
    """A bay's places without what a tower hides of them."""
    c0, c1 = bay.get("clip", ends)
    return max(ends[0], c0), min(ends[1], c1)


def _cut(ring, on, bay):
    """A recess's outline in the wall's own `a`, without what a tower hides."""
    return clip.between(ring, on.a(bay["clip"])) if "clip" in bay else ring


def _set(bands, foot):
    return [(foot if z0 is None else z0, z1, d) for z0, z1, d in bands]


def _lined(ring, blank):
    """A blind recess: one shallow plane with deeper grooves across it."""
    z = [z for _, z in ring]
    lines, at, bands = blank["lines"], min(z), []
    for line in sorted(v for v in lines if min(z) + 0.03 < v < max(z) - 0.08):
        bands += [(at, line, blank["d"]), (line, line + blank["wide"], blank["groove"])]
        at = line + blank["wide"]
    return strata.recess(ring, [*bands, (at, max(z), blank["d"])])


def top_openings(plan, n, bay):
    """The small openings on top of a bay: their places."""
    ends = edges(plan, n, bay)
    if bay["kind"] == "blank":
        return spread(ends, 2, plan["blank"]["between"])
    three = bay["kind"] == "arch" and bay["at"][1] - bay["at"][0] < 9
    count = bay.get("count", 3 if three else 4)
    return [
        seen(bay, c)
        for c in spread(ends, count, plan["top"]["between"])
        if seen(bay, c)[1] - seen(bay, c)[0] > 0.1
    ]


def arch_ring(plan, n, bay):
    """The outline of a bay's arch."""
    p, on = plan["arch"], n["on"]
    a0, a1 = on.a((bay["at"][0] + p["inset"], bay["at"][1] - p["inset"]))
    joint = [c for c in bay["at"] if c == n.get("joint")]
    if joint:  # the joint's double pier takes a little of both its bays
        extra = plan["wall"]["joint_pier"] - plan["wall"]["pier"]
        a0, a1 = (a0 + extra, a1) if joint[0] == bay["at"][on.sign < 0] else (a0, a1 - extra)
    radius = p["wide_radius"] if bay["kind"] == "wide" else None
    return _cut(strata.arch((a0, a1), p["foot"], p["crown"], radius), on, bay)


def recesses(plan, n):
    """All recesses of a side for strata.py."""
    out, on, foot = [], n["on"], n["foot"]
    for bay in n["bays"]:
        a, kind, blank = on.a(seen(bay, edges(plan, n, bay))), bay["kind"], plan["blank"]
        rows = bay.get("rows", ("top", "arch", "middle"))
        for c in top_openings(plan, n, bay):
            ring = box(*on.a(c), *plan["top"]["z"])
            made = _lined(ring, blank) if kind == "blank" else None
            out.append(made or strata.recess(ring, plan["top"]["bands"]))
        if kind == "plain":
            for row in plan["plain"].values():
                out.append(strata.recess(box(*a, *row["z"]), row["bands"]))
        else:
            ring, middle = arch_ring(plan, n, bay), box(*a, *plan["middle"]["z"])
            if kind == "blank":
                out += [_lined(ring, blank), _lined(middle, blank)]
            else:
                out.append(strata.recess(ring, plan["arch"]["bands"]))
                if "middle" in rows:
                    out.append(strata.recess(middle, plan["middle"]["bands"]))
        if bay["low"] == "blank":
            out.append(_lined(box(*a, foot, plan["low"]["slot"]["top"]), blank))
        elif bay["low"]:
            low = plan["low"][bay["low"]]
            made = strata.recess(box(*a, foot, low["top"]), _set(low["bands"], foot))
            if "floor" in low:  # the lowest storey's floor falls along the front
                z, fall = low["floor"]
                h = [z + fall * on.line.at(v)[0] for v in a]
                ring = [(a[0], foot), (a[1], foot), (a[1], h[1]), (a[0], h[0])]
                made["fill"].append((ring, 0.15, "wall"))
            out.append(made)
    for m in n.get("more", ()):
        solids = [(*on.a(v[:2]), *v[2:]) for v in m["solids"]] if "solids" in m else ()
        out.append(strata.recess(box(*on.a(m["at"]), *m["z"]), m["bands"], solids))
    return out


def piers(n):
    """The places of a side's piers, from one end to the other."""
    return sorted({c for bay in n["bays"] for c in bay["at"]})


def _within(n, c, half):
    return n["run"][0] + 0.2 < c - half and c + half < n["run"][1] + 1e-6


def tiles(plan, n):
    """The brick-red tiles: what is set into the strings, by the string's number, and those in the
    plain wall."""
    t, on, d = plan["tiles"], n["on"], plan["tiles"]["d"]
    rows, plain = {k: [] for k in range(len(plan["strings"]))}, []
    west = n["name"] == "west"  # there every tile is a small square

    joints = {c for bay in n["bays"] if bay["kind"] == "blank" for c in bay["at"]}

    def split(c, wide):
        """A tile's place; where a panel of a blank bay begins, the joint parts it."""
        ends = (c - wide / 2, c + wide / 2)
        if c not in joints:
            return [on.a(ends)]
        return [on.a((ends[0], c - t["gap"] / 2)), on.a((c + t["gap"] / 2, ends[1]))]

    def row(k, c, wide):
        if _within(n, c, wide / 2):
            rows[k] += [(*a, d, "tile") for a in split(c, wide)]

    for c in piers(n):
        corner = c in (0.525, 55.425, 106.525)
        c = {0.525: 0.5, 55.425: 55.55, 106.525: 106.4}.get(c, c)
        two = [c - t["joint"][1], c + t["joint"][1]] if c == n.get("joint") else [c]
        for k, wide in t["rows"]:
            wide = t["plain"] if west else 0.55 if corner else wide
            if len(two) > 1 and (k or west):
                for v in two:
                    row(k, v, t["plain"] if west else t["joint"][0])
            else:
                row(k, c, wide)
        uprights = [t["upright"], *([t["flank"]] if n.get("flank_tiles") else [])]
        for z0, z1, wide in uprights:
            for v in two:
                if _within(n, v, wide / 2):
                    plain.append((*on.a((v - wide / 2, v + wide / 2)), z0, z1, d, "tile"))
        z0, z1, wide = t["square"]
        if n["squares"] and _within(n, c, wide / 2):
            plain += [(*a, z0, z1, d, "tile") for a in split(c, wide)]
    for bay in n["bays"]:
        opened = top_openings(plan, n, bay)
        for left, right in () if west else zip(opened, opened[1:], strict=False):
            row(0, (left[1] + right[0]) / 2, t["rows"][0][1])
    return rows, plain


def walls(plan, n):
    """The wall's plain areas: up to the cornice, and over it as each bay has it."""
    w, on, (c0, c1) = plan["wall"], n["on"], n["run"]
    out, tops = [(*on.a((c0, c1)), n["foot"], w["cornice"])], w["tops"]
    at = c0
    for bay in n["bays"]:
        e0, e1 = edges(plan, n, bay)
        spans = [(at, e0, tops["pier"]), (max(at, e0), min(e1, c1), tops[bay["kind"]])]
        out += [(*on.a((a, b)), w["cornice"], z) for a, b, z in spans if b - a > 1e-6]
        at = e1
    if at < c1:
        out.append((*on.a((at, c1)), w["cornice"], tops["pier"]))
    if "notch" not in n:
        return out
    (g0, g1), foot, cut = on.a(n["notch"][:2]), n["notch"][2], []
    for a0, a1, z0, z1 in out:  # the wall round the gap for the fence
        if z1 <= foot or a1 <= g0 or a0 >= g1:
            cut.append((a0, a1, z0, z1))
            continue
        if z0 < foot:
            cut.append((a0, a1, z0, foot))
        cut += [(p, q, max(z0, foot), z1) for p, q in ((a0, g0), (g1, a1)) if q - p > 1e-6]
    return cut


def front(plan, n):
    """One front as a thick wall: [(material key, faces), ...]."""
    rows, plain = tiles(plan, n)
    strings = [(*s, rows[k]) for k, s in enumerate(plan["strings"])]
    pieces = strata.layout(walls(plan, n), recesses(plan, n), strings, plain)
    return list(skin(n["on"].line, pieces, plan["wall"]["thick"], "inner").items())


def cornice(plan):
    """The stepped cornice round the deck, broken where the south parapet has its fence."""
    w = {name: plan["sides"][name] for name in plan["sides"]}
    s1, u1 = w["north"]["face"], w["west"]["face"]
    g0, g1, _ = w["south"]["notch"]
    profile, last = [(-0.05, plan["wall"]["cornice"])], None
    for z, out in plan["cornice"]:
        profile += [(last or -0.05, z), (out, z)]
        last = out
    profile.append((last, plan["wall"]["cornice"]))
    ways = [
        [(s1, w["north"]["run"][0]), (s1, u1), (0.0, u1), (0.0, g1 + 0.02)],
        [(0.0, g0 - 0.02), (0.0, w["south"]["run"][0])],
        [(w["east"]["run"][0], 0.0), (w["east"]["run"][1], 0.0)],
    ]
    return [ring for way in ways for ring in blocks.strip(way, profile)]


def pent(plan, n, bay):
    """The roof of dark red sheet over an open bay, on brackets: (roof, brackets)."""
    p, on = plan["pent"], n["on"]
    c0, c1 = seen(bay, edges(plan, n, bay))
    a0, a1 = on.a((c0, c1))
    (out, z), cap = p["eave"], p["cap"]
    top, low = p["ridge"], p["under"]
    section = [(0.0, low), (out, z - p["thick"]), (out, z), (0.0, top), (-cap, top)]
    section += [(-cap, low + 0.02), (-0.05, low + 0.02)]
    roof = corners.strip(on.line, a0, a1, section)
    face = [(a0, -out, z), (a1, -out, z), (a1, 0.0, p["ridge"]), (a0, 0.0, p["ridge"])]
    ring = [(*on.line.at(a, d), h) for a, d, h in face]
    roof += seams.ribs(ring, p["pitch"], p["wide"], p["high"], 0.01)
    b, arms = p["brackets"], []
    count = max(2, round((a1 - a0) / b["pitch"]) + 1)
    for k in range(count):
        a = a0 + 0.1 + (a1 - a0 - 0.2) * k / (count - 1)
        arms += plates.bar(
            ((*on.line.at(a, 0.03), b["from"]), (*on.line.at(a, -b["reach"]), b["to"])),
            b["wide"],
            b["high"],
        )
    return roof, arms


def rail(line, ends, z, g, heights, post, top):
    """A guard behind an opening: rails at `heights` over the sill `z`, and its posts `post` apart,
    `top` high."""
    a0, a1, out, h = *ends, [], g["bar"] / 2
    for up in heights:
        out += plates.bar(((*line.at(a, g["d"]), z + up + h) for a in (a0, a1)), 2 * h, 2 * h)
    count = max(1, round((a1 - a0) / post))
    for k in range(1, count):
        a = a0 + (a1 - a0) * k / count
        p = h + 0.014  # a little thicker than the rails
        s, u = zip(line.at(a - p, g["d"] - p), line.at(a + p, g["d"] + p), strict=True)
        out += blocks.box(sorted(s), sorted(u), (z - 0.02, z + top))
    return out


def guards(plan, n):
    """The black guards behind the openings of a side."""
    g, out, line = plan["guard"], [], n["on"].line
    for bay in n["bays"]:
        if bay["kind"] in ("blank", "plain"):
            continue
        arch = arch_ring(plan, n, bay)
        for z in n.get("sills", g["sills"]):
            ends = n["on"].a(seen(bay, edges(plan, n, bay)))
            if z > plan["arch"]["foot"]:
                level = clip.between(arch, z=(z + g["rails"][-1], z + g["rails"][-1] + 0.1))
                ends = min(a for a, _ in level), max(a for a, _ in level)
            out += rail(
                line, (ends[0] - 0.02, ends[1] + 0.02), z, g, g["rails"], g["post"], g["rails"][-1]
            )
        if bay.get("guard"):
            low, high = g["slot"]["z"]
            ends = n["on"].a(seen(bay, edges(plan, n, bay)))
            out += rail(
                line,
                (ends[0] - 0.02, ends[1] + 0.02),
                low,
                g,
                [g["slot"]["rail"]],
                g["slot"]["post"],
                high - low + 0.02,
            )
    return out


def fence(plan):
    """The dark rails in the gap of the south parapet."""
    f, n = plan["fence"], side(plan, "south")
    a0, a1 = n["on"].a(n["notch"][:2])
    line, h, out = n["on"].line, f["bar"] / 2, []
    for z in f["rails"]:
        ends = [(*line.at(a, f["d"]), z + h) for a in (a0 - 0.02, a1 + 0.02)]
        out += plates.bar(ends, 2 * h, 2 * h)
    return out


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    out, roofs, arms, rails = [], [], [], []
    for name in plan["sides"]:
        n = side(plan, name)
        out.append((f"_{name}", front(plan, n), []))
        rails += guards(plan, n)
        for bay in n["bays"]:
            if bay["kind"] in ("arch", "wide"):
                made = pent(plan, n, bay)
                roofs += made[0]
                arms += made[1]
    out.append(("_cornice", [("wall", cornice(plan))], []))
    out.append(("_pent_roofs", [("roof", roofs), ("maroon", arms)], []))
    out.append(("_guards", [("rail", rails)], []))
    out.append(("_roof_fence", [("rail", fence(plan))], []))
    return out
