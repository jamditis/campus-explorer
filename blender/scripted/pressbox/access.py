"""How one gets to the press box: the deck with its seats before it on the stand, the landing with
the steps at its north side, the platform over the store, the stair at the back up to the upper
floor, and the frame that carries the tower behind the stand.

Pure; a part is (label, [(material key, faces), ...], rods), in the field's own frame.
"""

import math
from itertools import pairwise

from facade import steelwork
from facade.blocks import box
from facade.masonry import prism


def _guard(rail):
    """A pipe rail: (rods, the wire in it as one sheet that shows the same from both sides)."""
    path = [tuple(p) for p in rail["path"]]
    rods = steelwork.guard(path, rail["levels"], 1.5, "steel")
    wire = []
    if rail.get("mesh"):
        for p, q in pairwise(path):
            ring = [(*p[:2], p[2] + 0.06), (*q[:2], q[2] + 0.06)]
            ring += [(*e[:2], e[2] + rail["levels"][-1] - 0.03) for e in (q, p)]
            wire += [ring, ring[::-1]]
    return rods, wire


def _flight(foot, head, wide, risers, rail=0.95):
    """A steel stair with a rail on both sides: (faces, rods)."""
    (s0, u0, _), (s1, u1, _) = foot, head
    long = math.hypot(s1 - s0, u1 - u0)
    faces = steelwork.stairs(foot, head, wide, risers, deep=long / risers - 0.025)
    x, y = (s1 - s0) / long, (u1 - u0) / long
    rods = []
    for k in (-0.5, 0.5):
        off = k * (wide + 0.05)
        ends = [(s - off * y, u + off * x, z) for s, u, z in (foot, head)]
        rods += steelwork.guard(ends, [rail / 2, rail], 1.6, "steel")
    return faces, rods


def seat(s, u, z):
    """A stadium seat with its pan tipped up, as one closed solid: `u` the front of the pan and the
    back of the seat, `z` the floor, the underside, the top of the pan and the top of the back."""
    (u0, u1), (floor, under, pan, top) = u, z
    line = [(u0, under), (u1, under), (u1, top), (u1 - 0.05, top), (u1 - 0.09, pan), (u0, pan)]
    left, right = ([(e, *p) for p in line] for e in s)
    n = len(line)
    sides = [[left[i], left[(i + 1) % n], right[(i + 1) % n], right[i]] for i in range(n)]
    middle, back = sum(s) / 2, u1 - 0.06
    foot = box([middle - 0.04, middle + 0.04], [back - 0.04, back + 0.04], [floor, under])
    return [left[::-1], right, *sides], foot


def parts(plan):
    steel, white, red, wire, rods = [], [], [], [], []
    step, riser, floor = plan["deck"]
    for n in (step, riser):
        red += box(n["s"], n["u"], n["z"])
    steel += box(floor["s"], floor["u"], floor["z"])
    n = plan["seats"]
    for i in range(n["count"]):
        s = n["from"] + i * n["pitch"]
        shape, foot = seat((s, s + n["wide"]), n["u"], n["z"])
        white += shape
        steel += foot
    rails = ("deck_rail", "landing_rail", "platform_rail", "platform_edge", "back_rail")
    for key in (*rails, "stand_rail"):
        bars, sheet = _guard(plan[key])
        rods += bars
        wire += sheet
    for key in ("landing", "back_landing"):
        steel += box(plan[key]["s"], plan[key]["u"], plan[key]["z"])
    steel += prism(plan["platform"]["ring"], *plan["platform"]["z"])
    for foot, head, wide in plan["short_steps"]:
        faces, bars = _flight(foot, head, wide, 3)
        steel += faces
        rods += bars
    up = plan["up"]
    faces, bars = _flight(up["foot"], up["head"], up["wide"], up["risers"])
    steel += faces
    rods += bars
    red += prism(plan["shed"]["ring"], *plan["shed"]["z"])
    for p, q in plan["brackets"]:
        rods.append(("steel", 0.05, tuple(p), tuple(q)))
    back = plan["back_stair"]
    faces, bars = _flight(back["foot"], back["head"], back["wide"], back["risers"])
    frame = []
    f = plan["frame_posts"]
    for (s, u), head in zip(f["at"], f["head"], strict=True):
        h = f["wide"] / 2
        frame += box([s - h, s + h], [u - h, u + h], [f["foot"], head])
    for s, u in plan["back_posts"]:
        frame += box([s - 0.05, s + 0.05], [u - 0.05, u + 0.05], [f["foot"], 125.82])
    for (s0, u0), (s1, _), z in plan["beams"]:
        for a, b in pairwise(sorted(s for s, u in f["at"] if u == u0 and s0 - 0.2 < s < s1 + 0.2)):
            frame += box([a + 0.08, b - 0.08], [u0 - 0.07, u0 + 0.07], [z - 0.1, z + 0.1])
    seen = {"steel": steel, "white": white, "red": red, "wire": wire}
    return [
        ("", list(seen.items()), rods),
        ("_back_stair_UNVERIFIED", [("steel", faces)], bars),
        ("_frame_UNVERIFIED", [("steel", frame)], []),
    ]
