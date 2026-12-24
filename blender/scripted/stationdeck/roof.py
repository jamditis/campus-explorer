"""The open top storey of the station's parking deck: the deck between its parapets with the two
ramps that leave it, the lamps on the long ramp walls, signs, bollards, and the vents on the clock
tower's roof.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out. The key "painted" shows the plan's `markings`.
"""

from facade import blocks

from . import structure


def deck(d):
    """The deck and the ramps that come up to it; the feet of the ramps lie under the deck, where
    its paint must not show again."""
    n = len(d["levels"]) - 1
    floor, slopes = structure.deck(d, n), structure.ramps(d, n)
    painted, dark = list(floor["face"]), []
    for ring in slopes["face"]:
        s, u = (sum(p[k] for p in ring) / len(ring) for k in (0, 1))
        low = u < d["ends"]["over_south"] if s < d["lines"][1] else u > d["ends"]["over_north"]
        (dark if low else painted).append(ring)
    under = [ring for made in (floor, slopes) for key in ("back", "rim") for ring in made[key]]
    return [("painted", painted), ("slab", dark), ("tee", under)]


def pier_heads(p):
    """The columns' heads inside the long parapets, each under a white cap."""
    out, caps = [], []
    for s in p["s"]:
        for u in p["u"]:
            span, (z0, z1) = (u - p["half"], u + p["half"]), p["z"]
            out += blocks.box(s, span, (z0, z1 - p["cap"]))
            caps += blocks.box(s, span, (z1 - p["cap"], z1))
    return [("ramp_wall", out), ("white", caps)]


def lamps(p):
    """Black poles with three flat heads: two along the wall, one out over the outer bay."""
    out, lens = [], []
    h, (long, wide, high), (e, thick) = p["pole"] / 2, p["head"], p["plate"]
    a, b, deep = p["lens"]
    z = p["top"] - high
    for s, way in p["at"]:
        for u in p["u"]:
            out += blocks.box(
                (s - e / 2, s + e / 2),
                (u - e / 2, u + e / 2),
                (p["foot"], p["foot"] + 0.13 + thick),
            )
            out += blocks.box((s - h, s + h), (u - h, u + h), (p["foot"], p["top"]))
            for x, y in ((0, -1), (0, 1), (way, 0)):
                near, far = p["arm"], p["arm"] + long

                def span(r0, r1, half, c, k):
                    return sorted((c + k * r0, c + k * r1)) if k else (c - half, c + half)

                arm = [span(h, near, 0.04, c, k) for c, k in ((s, x), (u, y))]
                out += blocks.box(*arm, (z + 0.04, z + 0.12))
                head = [span(near, far, wide / 2, c, k) for c, k in ((s, x), (u, y))]
                out += blocks.box(*head, (z, z + high))
                m = (near + far) / 2
                glass = [span(m - a / 2, m + a / 2, b / 2, c, k) for c, k in ((s, x), (u, y))]
                lens += blocks.box(*glass, (z - deep, z + 0.01))
    return [("lamp", out), ("lens", lens)]


def signs(plan):
    """Small signs on thin posts along the walls; `across` those by a wall that runs along s."""
    n, plates, rods = plan["sign"], [], []
    (wide, high), top = n["plate"], n["high"]
    half, off = (-wide / 2, wide / 2), (0.03, 0.05)
    for group in plan["signs"]:
        x, y = (half, off) if group["across"] else (off, half)
        faces = []
        for s, u, z in group["at"]:
            rods.append(("lamp", n["post"], (s, u, z - 0.1), (s, u, z + top)))
            plate = [s + c for c in x], [u + c for c in y]
            faces += blocks.box(*plate, (z + top - high, z + top))
        plates.append((group["what"], faces))
    return plates, rods


def bollards(p, key="post"):
    out = []
    for s, u, z in p["at"]:
        r, top = p["radius"], z + p["high"]
        profile = [(r, z - 0.3), (r, top - 0.03), (0.6 * r, top)]
        out += [ring for faces in blocks.turned((s, u), profile, 10) for ring in faces]
    return [(key, out)]


def vents(p, towers):
    """Two boxes on the west slope of the clock tower's roof, with hoods of bright metal."""
    n, box, hood = towers["roof"], [], []
    for s, u in p["at"]:
        z = n["n"]["z"] + n["n"]["fall"] * (s - n["place"][0])
        h, (e, high), top = p["half"], p["hood"], z + p["over"]
        box += blocks.box((s - h, s + h), (u - h, u + h), (z - 0.35, top))
        hood += blocks.box((s - e, s + e), (u - e, u + e), (top, top + high))
    return [("roof", box), ("steel", hood)]


def parts(plan):
    d = structure.read()
    return [
        ("_deck", deck(d), []),
        ("_pier_heads", pier_heads(plan["pier_heads"]), []),
        ("_lamps", lamps(plan["lamps"]), []),
        ("_signs", *signs(plan)),
        ("_wall_end_marks", [("bollard", [r for b in plan["marks"] for r in blocks.box(*b)])], []),
        ("_bollards", bollards(plan["bollards"]), []),
        ("_tower_vents_UNVERIFIED", vents(plan["vents"], structure.read("towers")), []),
    ]
