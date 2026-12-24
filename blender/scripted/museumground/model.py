"""Things on the walk before the Yogi Berra Museum, from photographs of the front: the benches of
folded sheet metal, the steel drain in the kerb, the stakes of the street trees, the sign DO NOT
ENTER and the kneeling bronze catcher, made with the sculpting tools of streetcrossing/."""

import json
import math
from pathlib import Path

import bpy
import kit
import numpy as np
from streetcrossing import figures

HERE = Path(__file__).resolve().parent / "figures"
STEP = 0.011  # grid of the figure's surface, metres
TRIANGLES = 6500  # of the figure in the model
PLATE = 0.76  # radius of the dark plate it kneels on
SIDE = [(-0.27, 0.40), (-0.22, 0.44), (0.0, 0.425), (0.22, 0.44), (0.27, 0.40)]  # the bench across


def _place(plan):
    return kit.placer((*plan["at"], plan["foot"]), plan["angle"])


def build_bench(plan, name, long=1.9):
    """A sheet bent down at both edges on two pairs of crossed thin legs, u along it."""
    steel = kit.mat("metal", "sheet_bench", kit.srgb("#c4cbd0"), 0.4)
    legs = kit.mat("metal", "sheet_bench_legs", kit.srgb("#8d9193"), 0.4)
    place, b, half = _place(plan), kit.Builder(name), long / 2
    top = [place(u, v, z) for u in (-half, half) for v, z in SIDE]
    low = [place(u, v, z - 0.02) for u in (-half, half) for v, z in SIDE]
    n = len(SIDE)
    up = [(i, n + i, n + i + 1, i + 1) for i in range(n - 1)]
    b.faces(top, up, steel)
    b.faces(low, [f[::-1] for f in up], steel)
    rim = [*range(n), *range(2 * n - 1, n - 1, -1)]
    for i, j in zip(rim, rim[1:] + rim[:1], strict=True):
        b.faces([low[i], low[j], top[j], top[i]], [(3, 2, 1, 0), (0, 1, 2, 3)], steel)
    for u in (-half + 0.35, half - 0.35):
        for s in (-1, 1):
            b.beam(place(u - 0.12, s * 0.2, -0.01), place(u + 0.03, -s * 0.12, 0.42), 0.014, 0.014,
                   legs)  # fmt: skip
            b.beam(place(u + 0.12, s * 0.2, -0.01), place(u - 0.03, -s * 0.12, 0.42), 0.014, 0.014,
                   legs)  # fmt: skip
        b.beam(place(u, -0.2, 0.405), place(u, 0.2, 0.405), 0.02, 0.014, legs)
    return [b.finish(weld=0.0, recalc=False)]


def build_inlet(plan, name):
    """A drain in the kerb line: a rusty steel face with four slots, as high as the kerb, and its
    grate in the road, u along the kerb with the road to its right."""
    rust = kit.mat("metal", "drain_rust", kit.srgb("#8a5a24"), 0.85)
    dark = kit.mat("metal", "drain_slot", kit.srgb("#17130f"), 0.9)
    place, b, half = _place(plan), kit.Builder(name), plan["width"] / 2
    turn = plan["angle"]
    b.box(place(0, 0.09, 0.09), (plan["width"], 0.18, 0.28), rust, angle=turn)
    for k in range(4):
        u = -half + (k + 0.5) * plan["width"] / 4
        b.box(place(u, -0.002, 0.13), (0.2, 0.012, 0.06), dark, angle=turn)
    b.box(place(0, -0.17, 0.0), (plan["width"], 0.3, 0.03), rust, angle=turn)
    for k in range(9):
        u = -half + (k + 0.5) * plan["width"] / 9
        b.box(place(u, -0.17, 0.009), (0.06, 0.24, 0.02), dark, angle=turn)
    return [b.finish(weld=0.0)]


def build_stakes(plan, name):
    """Three dark stakes that lean a little out, round a young tree."""
    wood = kit.mat("wood", "tree_stake", kit.srgb("#4a423c"), 0.9)
    place, b = _place(plan), kit.Builder(name)
    for u, v in ((-0.27, 0.0), (0.27, 0.0), (0.0, 0.27)):
        b.beam(place(u, v, -0.1), place(u * 1.25, v * 1.25, 1.35), 0.05, 0.05, wood)
    return [b.finish(weld=0.0)]


def build_no_entry(plan, name):
    """A square white sign with the red disc and the white bar on a grey post, its top at `height`;
    it faces `angle`."""
    b, h, turn = kit.Builder(name), plan["height"], plan["angle"]
    red = kit.mat("sign", "no_entry_red", kit.srgb("#b3202c"), 0.45)
    white = kit.mat("sign", "no_entry_white", kit.srgb("#eeeeea"), 0.45)
    post = kit.mat("metal", "no_entry_post", kit.srgb("#8d9193"), 0.45, metal=0.5)
    place, mid = _place(plan), h - 0.32
    b.box(place(0, 0, h / 2 - 0.03), (0.05, 0.05, h), post, angle=turn)
    b.box(place(0.03, 0, mid), (0.008, 0.61, 0.61), white, angle=turn)
    disc = [math.tau * k / 28 for k in range(28)]
    b.faces([place(0.036, 0.285 * math.cos(a), mid + 0.285 * math.sin(a)) for a in disc],
            [tuple(range(28))], red)  # fmt: skip
    bar = [(-0.22, -0.045), (0.22, -0.045), (0.22, 0.045), (-0.22, 0.045)]
    b.faces([place(0.038, v, mid + z) for v, z in bar], [(0, 1, 2, 3)], white)
    return [b.finish(weld=0.0, recalc=False)]


def catcher():
    """The figure's parts, its sole and knee cut level with the plate."""
    figure = json.loads((HERE / "catcher.json").read_text())
    return [*figure["parts"], figures.GROUND]


def build_catcher(plan, name):
    """The kneeling catcher on his dark round plate; he looks to the right of `angle`."""
    bronze = kit.mat("metal", "catcher_bronze", kit.srgb("#2a2725"), 0.42, metal=0.35)
    stone = kit.mat("stone", "catcher_plate", kit.srgb("#2c2c2e"), 0.85)
    verts, quads = figures.mesh(catcher(), STEP)
    b = kit.Builder(f"{name}_figure")
    b.faces(verts.tolist(), quads.tolist(), bronze, smooth=True)
    full = b.finish(weld=0.0, recalc=False)
    thin = full.modifiers.new("thinned", "DECIMATE")
    thin.ratio = TRIANGLES / (2 * len(quads))
    seen = full.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = bpy.data.meshes.new_from_object(seen)
    full.modifiers.clear()
    old, full.data = full.data, mesh
    bpy.data.meshes.remove(old)
    turn = math.radians(plan["angle"] - 180)  # the figure looks along its own y
    c, s = math.cos(turn), math.sin(turn)
    at = np.empty(3 * len(mesh.vertices))
    mesh.vertices.foreach_get("co", at)
    x, y, z = at.reshape(-1, 3).T
    x0, y0 = plan["at"]
    z0 = plan["foot"] + 0.07
    mesh.vertices.foreach_set("co", np.c_[x0 + x * c - y * s, y0 + x * s + y * c, z0 + z].ravel())
    mesh.update()
    p = kit.Builder(f"{name}_plate")
    ring = [
        (x0 + PLATE * math.cos(a), y0 + PLATE * math.sin(a))
        for a in (math.tau * k / 40 for k in range(40))
    ]
    p.prism(ring, plan["foot"] - 0.05, z0, stone)
    return [full, p.finish()]
