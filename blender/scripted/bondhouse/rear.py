"""What stands behind and beside the main block of Bond House: the rear wing, the flat-roofed block,
the bays and the low porches. The scan gives their places and roofs; the walls follow the front.
Pure; faces are rings of (s, u, z) that look out.
"""

from facade import blocks, timbersash
from facade.blocks import side
from facade.gables import sheet
from facade.lines import Line, grown
from facade.mass import upright
from facade.outline import Outline

from . import joinery

EAVE = [
    (-0.02, -0.16), (0.2, -0.16), (0.2, -0.11), (0.22, -0.09), (0.25, -0.06), (0.29, -0.03),
    (0.3, -0.02), (0.3, 0.0), (-0.02, 0.0),
]  # fmt: skip


def walls(plan, b):
    """One block with its boards, corner boards, frieze and windows."""
    ring = [tuple(p) for p in b["ring"]]
    names = {k: int(k) for k in b["sides"]}
    block, made, wide = Outline(ring, (plan["sill"], b["top"]), names), [], plan["wide"]
    for name, spec in b["sides"].items():
        line, long = side(ring, names[name])
        a0, a1 = spec.get("from", 0.0), spec.get("to", long)
        spots = [
            {**plan["kinds"][kind], "a": (m - wide / 2, m + wide / 2)}
            for kind, m in spec["windows"]
        ]
        for w in spots:
            joinery.pane(block, name, w["a"], w["z"])
            made.append(joinery.window(line, w))
        holes = []
        if "door" in spec:
            leaf, holes = door(line, spec["door"], plan["door"], plan["foot"])
            made.append(leaf)
        z0, z1 = b["stone"], b["boards"]
        ends = spec["corner"]
        # at a corner the boards stop behind the corner boards, elsewhere run into the next wall
        apart = 0.0 if spec.get("butt") else 0.02
        x0 = a0 + 0.03 if "near" in ends else a0 - apart
        x1 = a1 - 0.03 if "far" in ends else a1 + apart
        outline = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        openings = [joinery.clear(w) for w in spots] + holes
        over = names[name] % 2 == 0

        def band(z, out, deep=0.01, line=line, a1=a1, ends=ends, over=over):
            return joinery.girdle(line, a1, z, out, ends, over, deep)

        made.append(
            {
                "wall": joinery.courses(line, outline, openings, joinery.BEAT),
                "trim": [
                    *joinery.corner(line, long, (z0, z1), ends, over),
                    *band(b["frieze"], 0.045),
                    *band((z0 - 0.03, z0), 0.06),
                ],
                "stone": band((plan["foot"], z0 - 0.03), 0.045, 0.05),
            }
        )
    return joinery.merge(block.faces("wall", "wall"), *made)


def door(line, middle, d, foot):
    """A panelled door with its casing and the steps before it."""
    a, z = (middle - d["wide"] / 2, middle + d["wide"] / 2), d["z"]
    trim = timbersash.casing(line, a, z, joinery.CASE, 0.036)
    leaf = timbersash.bar(line, a, (z[0] - 0.02, z[1]), (-0.018, 0.01))
    for lo, hi in ((0.15, 0.65), (0.8, 1.45)):
        leaf += timbersash.bar(
            line, (a[0] + 0.14, a[1] - 0.14), (z[0] + lo, z[0] + hi), (-0.036, 0.0)
        )
    stone, back, wide = [], 0.0, 0.15
    for reach, top in d["stoop"]:  # each step stands against the one before it
        spot = (a[0] - wide, a[1] + wide), (foot, top), (-reach, 0.02 - back)
        stone += timbersash.bar(line, *spot)
        back, wide = reach, wide + 0.04
    e = joinery.CASE - 0.02
    return {"trim": trim, "door": leaf, "stone": stone}, [
        (a[0] - e, a[1] + e, z[0] - 0.2, z[1] + e)
    ]


def gables(plan):
    """The walls under the gables of the rear wing, and under the back of the front gable where it
    stands over the flat roof (`strip`: what of it goes on down to that roof)."""
    wall = []
    for g in plan["gables"]:
        line = Line(g["at"], g["heading"])
        (a, z), (k0, k1), top, low = g["apex"], g["falls"], g["top"], g["low"]
        left, right = a - (z - top) / k0, a + (z - top) / k1
        ring = [(left, top), (right, top), (a, z)]
        field = [
            [
                (left + 0.05, low),
                (right - 0.05, low),
                (right - 0.05, top),
                (a, z - 0.03),
                (left + 0.05, top),
            ]
        ]
        if "strip" in g:
            x0, x1 = g["strip"]
            ring = [
                (left, top),
                (x0, top),
                (x0, low - 0.05),
                (x1, low - 0.05),
                (x1, top),
                (right, top),
                (a, z),
            ]
            inner = (x0 + 0.02, x1 - 0.02)
            field = [[(inner[0], low), (inner[1], low), (inner[1], top), (inner[0], top)]]
            field.append([(left + 0.05, top), (right - 0.05, top), (a, z - 0.03)])
        wall += upright(line, ring, (0.0, 0.28))
        for outline in field:
            wall += joinery.boards(line, outline)
    return {"wall": wall}


def hipless(plan):
    """The lean-to over the back porch, its boards and gutter edge."""
    n = plan["lean"]
    (s0, s1), (u0, u1), (z0, z1) = n["s"], n["u"], n["z"]
    top = [(s0, u0, z0), (s0, u1, z1), (s1, u1, z1), (s1, u0, z0)]
    skin = sheet([top[::-1]], 0.03)
    low, e = n["ends"]
    ring = [
        (u0, low),
        (u1 - e, low),
        (u1 - e, z1 + (z0 - z1) * e / (u1 - u0) - 0.03),
        (u0, z0 - 0.03),
    ]
    line = blocks.side([(s1 - 0.25, 0.0), (s1 - 0.25, 1.0), (0.0, 0.5)], 0)[0]
    ends = upright(line, ring, (0.0, s1 - s0 - 0.5))
    edge = [(s1 - 0.02, u1 - e), (s0 + 0.02, u1 - e)]
    board = [
        (-0.02, low + 0.03),
        (e - 0.02, low + 0.03),
        (e, z1 - 0.06),
        (e, z1 - 0.032),
        (-0.02, z1 - 0.032),
    ]
    return {"membrane": skin, "trim": [*ends, *blocks.strip(edge, board, [0.0, 0.0])]}


def lids(plan):
    """The flat roofs of the low parts inside a pale moulding: dark, or brown as the big ones."""
    rings = {b["name"]: [tuple(p) for p in b["ring"]] for b in plan["blocks"]}
    trim, lid = [], {}
    for n in plan["lids"]:
        ring, z = rings[n["name"]], n["z"]
        trim += blocks.loop(ring, [(o, z + h) for o, h in EAVE])
        out = grown(ring, 0.27)
        s, u = zip(*out, strict=True)
        lid.setdefault(n["of"], []).extend(
            blocks.box((min(s), max(s)), (min(u), max(u)), (z - 0.06, z + 0.015))
        )
    return {"trim": trim, **lid}


def parts(plan):
    built = {b["name"]: walls(plan, b) for b in plan["blocks"]}
    low = joinery.merge(
        *(built[k] for k in ("south bay", "corner porch", "back porch", "north porch"))
    )
    high = joinery.merge(*(built[k] for k in ("wing", "flat block")), gables(plan))
    return [
        ("_roofs", list(joinery.merge(lids(plan), hipless(plan)).items()), []),
        ("_wing_walls_UNVERIFIED", list(high.items()), []),
        ("_north_bay_UNVERIFIED", list(built["north bay"].items()), []),
        ("_low_porches_UNVERIFIED", list(low.items()), []),
    ]
