"""CarParc Diem inside, as far as it shows through the openings: the closed levels with their ramps,
the ceilings' stems, girders and columns, the walls beside the ramps, lamps, and the steel stair in
the open bay at the north-west corner.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out.
"""

from facade import blocks, plates

from . import structure


def slabs(d):
    """The closed levels and their ramps: [(material key, faces), ...]."""
    out = {"painted": [], "slab": [], "tee": []}
    for n in range(len(d["levels"]) - 1):
        for made in [structure.decks(d, n)] + ([structure.ramp(d, n)] if n else []):
            out["painted"] += made["face"]
            out["slab"] += made["rim"]
            out["tee"] += made["back"]
    return list(out.items())


def lamps(d, p):
    """The lamps under every ceiling, in three rows along the aisles."""
    out, (s0, s1) = [], d["inside"]["s"]
    for n in range(1, len(d["levels"])):
        for u in p["rows"]:
            s = s0 + p["first"]
            while s < s1 - 1:
                in_stair = s > d["stair"]["s"] - 1 and u > d["stair"]["u"] - 1
                if not in_stair and not (s > d["towers"]["north"]["s"] and u < 12):
                    ends = [
                        (s, u + v * p["long"] / 2, structure.surface(d, n, s, u) - 0.45)
                        for v in (-1, 1)
                    ]
                    out += plates.bar(ends, p["wide"], p["high"])
                s += p["pitch"]
    return out


def flight(p, s, foot, head):
    """One flight along u from (u, z) up to (u, z): (stringers and steps, its hand rails)."""
    (u0, z0), (u1, z1), half = foot, head, p["wide"] / 2
    steel, rails, n = [], [], round((z1 - z0) / 0.168)
    for side in (s - half, s + half):
        ends = [(side, u, z + 0.12) for u, z in (foot, head)]
        steel += plates.bar(ends, 0.06, p["stringer"])
        rails += plates.bar([(side, u, z + p["rail"]) for u, z in (foot, head)], 0.045, 0.045)
    for k in range(1, n):
        u, z = u0 + (u1 - u0) * k / n, z0 + (z1 - z0) * k / n
        tread = (s - half + 0.03, s + half - 0.03), (u - 0.15, u + 0.13), (z - 0.04, z)
        steel += blocks.box(*tread)
    return steel, rails


def stair(d, p):
    """The steel stair: from every level's landing in the west a flight along the north front up to
    a landing in the east, and one behind it back to the next level."""
    (s0, s1), (east, west), (u0, u1) = p["s"], p["u"], p["landings"]
    behind, front = s0 + p["wide"] / 2, s1 - p["wide"] / 2
    levels, flights = d["levels"], [(behind, p["ground"], (west, d["levels"][0]))]
    out, rails = [], []
    for z0, z1 in zip(levels, levels[1:], strict=False):
        half = (z0 + z1) / 2
        flights += [(front, (west, z0), (east, half)), (behind, (east, half), (west, z1))]
        out += blocks.box((s0, s1), (u0, east), (half - 0.12, half))
    for z in levels[:-1]:
        out += blocks.box((d["stair"]["s"], s1), (west, u1), (z - 0.12, z))
    out += blocks.box((d["stair"]["s"], s1), (west, u1), (levels[-1] - 0.14, levels[-1] - 0.02))
    for way in flights:
        made = flight(p, *way)
        out += made[0]
        rails += made[1]
    foot, posts = p["ground"][1] - 0.4, []
    for u in (east, west):  # none shows in front of the flights: there the landings meet the wall
        posts += blocks.box((s0 - 0.06, s0 + 0.06), (u - 0.06, u + 0.06), (foot, levels[-1]))
    return [("steel", out), ("post", posts), ("rail", rails)]


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    d, levels = structure.read(), range(1, 8)
    foot = 115.5
    walls = [ring for side in ("east", "west") for ring in structure.ramp_wall(d, side, foot)]
    r, w, y = plan["retaining"], plan["stair_wall"], plan["pipes"]
    pipes = [("bollard", y["radius"], *((y["s"], u, z) for z in y["z"])) for u in y["u"]]
    stems = [ring for n in levels for ring in structure.stems(d, n)]
    beams = [ring for n in levels for ring in structure.girders(d, n)]
    return [
        ("_slabs_UNVERIFIED", slabs(d), []),
        ("_ramp_walls", [("ramp_wall", walls)], []),
        (
            "_retaining_wall_UNVERIFIED",
            [("inner", blocks.box(*r.values())), ("tan", blocks.box(*w.values()))],
            [],
        ),
        ("_columns_UNVERIFIED", [("tee", beams + structure.columns(d))], []),
        ("_ceiling_stems_UNVERIFIED", [("tee", stems)], []),
        ("_pipes_UNVERIFIED", [], pipes),
        ("_lamps_UNVERIFIED", [("tube", lamps(d, plan["lamps"]))], []),
        ("_stair_UNVERIFIED", stair(d, plan["stair"]), []),
    ]
