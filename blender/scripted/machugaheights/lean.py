"""The low part along the east front of Mills Hall: a storey with a flat gravel roof behind a steep
band of tiles, and the thin canopy over the dock at its south end. No photograph shows its walls;
the roof is the laser scan's. Pure, in the hall's frame."""

from facade import blocks, tiled


def parts(plan):
    (s0, s1), (u0, u1) = plan["s"], plan["u"]
    r, (z0, z1) = plan["roof"], plan["z"]
    out, back = r["over"], r["deep"] - r["over"]
    ring = [(s0, u0), (s1, u0), (s1, u1), (s0, u1)]
    skins = blocks.shell(ring, z0, z1)
    eave = [(s0 - out, u1), (s0 - out, u0 - out), (s1 + out, u0 - out), (s1 + out, u1)]
    crest = [(s0 + back, u1), (s0 + back, u0 + back), (s1 - back, u0 + back), (s1 - back, u1)]
    low, high = (
        [(*p, z) for p in points] for points, z in ((eave, r["eave"]), (crest, r["crest"]))
    )
    made = [("wall", skins["wall"]), ("gravel", skins["dark"])]  # its flat top
    made += tiled.roof(low, high, plan["tiles"], (1, 2)) + tiled.crown(high, plan["tiles"])
    for what, profile in plan["trim"]:
        path = crest if what == "red" else eave
        made.append((what, blocks.strip(path, [tuple(p) for p in profile])))
    c = plan["canopy"]
    made.append(("canopy", blocks.box(c["s"], c["u"], c["z"])))
    return [("_UNVERIFIED", made, [])]
