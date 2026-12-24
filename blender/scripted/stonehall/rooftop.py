"""What stands on the roofs: round exhaust fans on their curbs, a duct beside the slab, vent pipes,
the drains, and the two machines with their ducts that stand there since 2023. Pure; `parts` as in
slab.py, the numbers are in rooftop.json."""

from itertools import pairwise

from facade import blocks
from facade.mass import extruded


def _fan(f):
    """A round hood on a square curb that ends at the height `top`."""
    (s, u), r, top, foot = f["at"], f["radius"], f["top"], f["foot"]
    curb = blocks.box((s - r, s + r), (u - r, u + r), (foot, foot + f["curb"]))
    z = foot + f["curb"] - 0.01
    if f.get("drum"):  # an upright drum under a shallow cap
        profile = [(r, z), (r, top - 0.1), (0.8 * r, top - 0.03), (0.4 * r, top)]
        return curb, *blocks.turned((s, u), profile)
    neck, hood = 0.62 * r, top - 0.45 * (top - z)
    profile = [(neck, z), (neck, hood), (r, hood), (r, hood + 0.12), (0.7 * r, top), (0.12, top)]
    skin, flat = blocks.turned((s, u), profile)
    return curb, skin, flat


def _machines(p):
    """Grey boxes on two sleepers with a round fan opening in the top, their white ducts and a
    conduit that lies on the roof."""
    boxes, white, dark, foot = [], [], [], p["fans"][0]["foot"]
    for m in p["machines"]:
        (s0, s1), u, z = m["s"], m["u"], m["z"]
        boxes += blocks.box(m["s"], u, z)
        for s in (s0 + 0.4, s1 - 0.6):
            white += blocks.box((s, s + 0.2), (u[0] + 0.1, u[1] - 0.1), (foot, z[0] + 0.02))
        *at, r = m["fan"]
        for part in blocks.turned(at, [(r, z[1] - 0.02), (r, z[1] + 0.04)]):
            dark += part
    for d in p["ducts"]:
        white += blocks.box(d["s"], d["u"], d["z"])
    way = [(*q, foot + 0.1) for q in p["conduit"]]
    rods = [("box", 0.03, a, b) for a, b in pairwise(way)]
    return [("box", boxes), ("vent", white), ("slot", dark)], rods


def parts(p):
    curbs, skins, flats = [], [], []
    for f in p["fans"]:
        curb, skin, flat = _fan(f)
        curbs, skins, flats = curbs + curb, skins + skin, flats + flat
    for v in p["pipes"]:
        skin, flat = blocks.turned(v["at"], [(v["radius"], v["foot"]), (v["radius"], v["top"])], 10)
        skins, flats = skins + skin, flats + flat
    d = p["duct"]
    sides, ends = extruded([tuple(q) for q in d["section"]], d["s"])
    pieces = [
        ("membrane", curbs),
        ("round steel", skins),
        ("steel", flats),
        ("duct", [*sides, *ends]),
    ]
    c, drains = p["drains"], []
    for at in c["at"]:
        for part in blocks.turned(at, [(c["radius"], c["foot"]), (c["radius"], c["top"])], 10):
            drains += part
    return [
        ("_vents", pieces, []),
        ("_drains", [("slot", drains)], []),
        ("_machines_UNVERIFIED", *_machines(p)),
    ]
