"""The railway's bridge over Clove Road, from the numbers in bridge.json: a deck of concrete on
steel girders, the kerbs that hold the ballast, a ledge along the east side, railings, and the two
abutments with the seats the girders lie on.

Everything stands in the bridge's own frame: `u` along the abutments (east), `v` along the tracks
(north), from the origin `at` turned by `angle`."""

import kit
import layout
from clovebridge import span

CONCRETE = ("concrete", "bridge", (0.46, 0.45, 0.42), 0.85, 0.0)
GIRDER = ("metal", "girder", (0.16, 0.15, 0.14), 0.7, 0.0)
BALLAST = "#67625c"  # as the bed of the area trackbed
GRAVEL = ("gravel", layout.tone(dict(kind="gravel", colour=BALLAST)), BALLAST, 0.95, 0.0)
RAIL = ("metal", "yogi_stadium_galvanised_mast", "#a7acaf", 0.5, 0.5)


def build(plan, name):
    mats = {
        k: kit.mat(m[0], m[1], kit.srgb(m[2]) if isinstance(m[2], str) else m[2], *m[3:])
        for k, m in {"concrete": CONCRETE, "steel": GIRDER, "gravel": GRAVEL, "rail": RAIL}.items()
    }
    b, place = kit.Builder(name), kit.placer(plan["at"], plan["angle"])
    for part, u0, u1, v0, v1, z0, z1 in span.boxes(plan):
        mid = place((u0 + u1) / 2, (v0 + v1) / 2, (z0 + z1) / 2)
        b.box(mid, (u1 - u0, v1 - v0, z1 - z0), mats[part], angle=plan["angle"])
    for u, v0, v1, foot in plan["railings"]:
        top, step = foot + 1.07, (v1 - v0) / max(1, round((v1 - v0) / 2.2))
        for z in (top, foot + 0.56):
            b.tube(place(u, v0, z), place(u, v1, z), 0.03, mats["rail"], 5, caps=False)
        for k in range(round((v1 - v0) / step) + 1):
            v = v0 + step * k
            b.tube(place(u, v, foot - 0.05), place(u, v, top), 0.03, mats["rail"], 5, caps=False)
    return [b.finish(weld=0.0)]
