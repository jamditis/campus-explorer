"""Headless Blender smoke test for CI.

Builds a tiny generated scene (ground, a lot slab, a straight curb run and a
true-arc curb return), checks the project's geometry rules on it, renders one
small Cycles CPU frame and exports a GLB the way the web viewer pipeline does.

Run: blender --background --factory-startup --python blender/smoke_test.py -- OUT_DIR
Nothing it writes is meant to be committed.
"""

import json
import math
import os
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
OUT = os.path.abspath(argv[0] if argv else "smoke-out")
os.makedirs(OUT, exist_ok=True)

failures = []


def check(ok, msg):
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok:
        failures.append(msg)


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# Ground and a lot slab raised above it (lot paving is only ever raised).
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
ground = bpy.context.active_object
ground.name = "Ground"
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.05))
lot = bpy.context.active_object
lot.name = "Lot_slab"
lot.scale = (10, 6, 0.1)
bpy.ops.object.transform_apply(scale=True)


def curb_from_points(name, pts, width=0.15, height=0.15):
    """Extrude a polyline into a simple curb mesh."""
    verts, faces = [], []
    for i, p in enumerate(pts):
        q = pts[i + 1] if i + 1 < len(pts) else p + (p - pts[i - 1])
        d = (q - p).normalized()
        n = Vector((-d.y, d.x, 0)) * (width / 2)
        for off in (n, -n):
            verts.append(p + off)
            verts.append(p + off + Vector((0, 0, height)))
    for i in range(len(pts) - 1):
        a = i * 4
        b = a + 4
        faces += [(a, b, b + 1, a + 1), (a + 2, a + 3, b + 3, b + 2), (a + 1, b + 1, b + 3, a + 3)]
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    return ob


# Straight run along the lot's south edge, then a true arc (r = 3 m) return.
straight = [Vector((x, -3.1, 0.1)) for x in [-5 + i * 0.5 for i in range(21)]]
cx, cy, r = 5.0, -0.1, 3.0
arc = [
    Vector((cx + r * math.cos(t), cy + r * math.sin(t), 0.1))
    for t in [-math.pi / 2 + i * (math.pi / 2) / 16 for i in range(1, 17)]
]
curb = curb_from_points("Curb_S_straight_plus_arc", straight + arc)

# Rule: the straight run must be straight (max lateral deviation < 1 mm).
dev = max(abs(p.y - straight[0].y) for p in straight)
check(dev < 0.001, f"straight run lateral deviation {dev * 1000:.2f} mm < 1 mm")

# Rule: the arc must be a true arc (radius spread < 1 mm).
radii = [math.hypot(p.x - cx, p.y - cy) for p in arc]
check(max(radii) - min(radii) < 0.001, "arc points share one radius within 1 mm")

# Rule: lot slab top sits on or above the ground (raise-only paving).
top = max((lot.matrix_world @ v.co).z for v in lot.data.vertices)
check(top >= 0.0, f"lot slab top {top:.3f} m is not below ground")

# The scripted build's furniture and plants: one of each stands on the ground, named as inferred.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripted"))
import build as scripted_build  # noqa: E402
import details  # noqa: E402
import fixtures  # noqa: E402
import furniture  # noqa: E402
import geom  # noqa: E402
import layout  # noqa: E402
import plants  # noqa: E402
from kasseraccess import model as terrace_model  # noqa: E402
from kasseraccess import terrace  # noqa: E402

LEVEL = 3.0
extent = {"post_lamp": 4.6, "bollard": 1.0, "strap_bench": 0.87, "directory": 2.3}
extent |= {"blue_light": 2.4, "flagpole": 8.0, "table_chairs": 0.88, "string_lights": 3.15}
extent |= {"game_table": 0.765}
check(set(extent) == set(furniture.KINDS), "every kind of furniture is tried")
check(set(furniture.KINDS) <= layout.POINT_KINDS, "a plan may use every kind of furniture")
check(set(furniture.MARKS) == layout.FLAGS, "a plan may fly every flag")
made = {}
for i, (kind, top) in enumerate(extent.items()):
    p = {"name": kind, "kind": kind, "unverified": "test"}
    if kind == "flagpole":
        p |= {"height": top, "flags": sorted(layout.FLAGS)}
    if kind == "string_lights":
        p |= {"poles": [[20, 8], [25, 9], [30, 8]], "wires": [[0, 1], [1, 2]]}
    layout.check_point(p)
    at = (-18 + 4 * i, 12, LEVEL)
    made[kind] = (furniture.make(p, f"SW_smoke_{kind}", at, 30, lambda x, y: LEVEL), top)
p = {"name": "high lamp", "kind": "post_lamp", "footing": 0.15, "unverified": "test"}
layout.check_point(p)
made["lamp on a footing"] = (furniture.make(p, "SW_smoke_high", (18, 12, LEVEL), 0, None), 4.75)
p = {"name": "shade", "kind": "table_chairs", "umbrella": "#a8323a", "unverified": "test"}
layout.check_point(p)
made["umbrella"] = (furniture.make(p, "SW_smoke_shade", (22, 12, LEVEL), 0, None), 2.64)
detail = {"equipment_box": 1.3, "cover": 0.012, "post_sign": 2.3, "hall_sign": 1.53}
detail |= {"planter": 0.7, "hydrant": 0.76, "vent_pipe": 0.9, "street_lamp": 6.7}
detail |= {"garden_chair": 1.0, "shelter": 2.5, "flood_pole": 8.1}
check(set(detail) == set(details.KINDS), "every kind of detail is tried")
check(set(details.KINDS) <= layout.POINT_KINDS, "a plan may use every kind of detail")
for i, (kind, top) in enumerate(detail.items()):
    p = {"name": kind, "kind": kind, "unverified": "test"}
    layout.check_point(p)
    at = (-18 + 4 * i, 24, LEVEL)
    made[kind] = (details.make(p, f"SW_smoke_{kind}", at, 30)[0], top)
pot = {"name": "pot", "kind": "planter", "look": "red", "height": 0.5, "plant": 0.4}
pot, plant = details.make(pot, "SW_smoke_pot", (-18, 28, LEVEL), 0)
check(abs(plant.location.z - LEVEL - 0.44) < 1e-6, "a planter's plant stands on its earth")
for kind, top in (("rail_tubes", 1.02), ("rail_pickets", 1.03), ("rail_panels", 1.0)):
    line = [(0, 28), (4, 28), (4, 31)]
    rail = details.rail(f"SW_smoke_{kind}", line, ground=lambda x, y: LEVEL, kind=kind)
    made[kind] = (rail, top)
beam = details.rail("SW_smoke_beam", [(12, 28), (16, 28)], 0.75, kind="rail_beam", foot=LEVEL)
zs = [v.co.z - LEVEL for v in beam.data.vertices if v.co.y > 28.08]  # the beam, left of its posts
check(abs(max(zs) - 0.75) < 1e-6 and abs(min(zs) - 0.44) < 1e-6, "a guard rail carries its beam")
own = {"style": "wave", "length": 2.15}
made["wave rack"] = (fixtures.bike_rack("SW_smoke_wave", (12, 31, LEVEL), 20, 4, **own), 0.85)
own = {"colour": "#e8e8e3", "lid": "#2459a6"}
made["coloured bin"] = (fixtures.litter_bin("SW_smoke_bin", (14, 31, LEVEL), 0, **own), 1.2)
own = {"width": 1.1, "height": 0.6, "colour": "#74594f"}
stone = fixtures.boulder("SW_smoke_boulder", (16, 31, LEVEL), 30, 1.4, **own)
zs = [v.co.z - LEVEL for v in stone.data.vertices]
check(-0.35 < min(zs) < -0.1 and abs(max(zs) - 0.6) < 0.01, "a boulder lies in the ground")
sign = {"width": 0.75, "board": 0.75, "height": 3.05, "colour": "#b3202c", "word": "STOP"}
made["stop sign"] = (details.post_sign("SW_smoke_stop", (18, 31, LEVEL), 30, **sign), 3.05)
high = [(-10, 31), (-9.2, 31)]
made["garden pier"] = (details.pier("SW_smoke_pier", high, 0.8, LEVEL + 1.0, LEVEL - 0.1), 1.055)
chain = details.chain("SW_smoke_chain", [(-8, 31), (-6, 31)], 0.8, ground=lambda x, y: LEVEL)
zs = [v.co.z - LEVEL for v in chain.data.vertices]
check(0.6 < min(zs) < 0.66 and max(zs) < 0.83, "a chain hangs between its posts")
word = {"at": (0, 34), "angle": 20, "text": "GREEN", "height": 0.24}
word = details.lettering("SW_smoke_word", word, lambda x, y: LEVEL)
check(all(f.normal.z > 0.99 for f in word.data.polygons), "inlaid letters look up")
stair = details.rail("SW_smoke_stair", [(8, 28), (12, 28)], 0.9, foot=[LEVEL + 2, LEVEL])
zs = [v.co.z - LEVEL for v in stair.data.vertices]
check(max(zs) > 2.85 and min(zs) < 0, "a handrail follows the levels the plan gives")
own = {"foot": [LEVEL + 2, LEVEL], "middle": False, "loops": True}
stair = details.rail("SW_smoke_loops", [(14, 28), (18, 28)], 0.9, **own)
xs = [v.co.x for v in stair.data.vertices]
check(min(xs) < 13.72 and max(xs) > 18.28, "a handrail's ends run on past its last posts")
for i, look in enumerate(plants.LOOKS):
    p = {"name": look, "kind": "clump", "look": look}
    layout.check_point(p)
    at = (-18 + 3 * i, 16, LEVEL)
    made[f"clump {look}"] = (plants.clump(f"SW_smoke_{look}", at, 40, look, 0.8), 0.8)
bpy.context.view_layer.update()
for kind, (ob, top) in made.items():
    zs = [(ob.matrix_world @ v.co).z - LEVEL for v in ob.data.vertices]
    ok = -0.2 <= min(zs) <= 0.0 and abs(max(zs) - top) < 0.05
    check(ok, f"{kind}: from {min(zs):.2f} to {max(zs):.2f} m over the ground, {top} m asked")
    faces = len(ob.data.polygons)
    check(ob.name.endswith("_UNVERIFIED") and 0 < faces < 1600, f"{kind}: {ob.name}, {faces} faces")
row = plants.hedge("SW_smoke_hedge", [(8, 24), (14, 24)], lambda x, y: LEVEL, 0.8, 0.9)
mats = [m.name for m in row.data.materials]
check(mats == ["SW_foliage_clump_hedge_evergreen", "SW_foliage_hedge_core"], f"a hedge: {mats}")
core = [p for p in row.data.polygons if p.material_index == 1]
check(max(row.data.vertices[i].co.z for p in core for i in p.vertices) > 0.6, "a hedge is solid")
again = plants.clump("SW_smoke_again", (0, 20, LEVEL), 0, "green", 0.5)
check(again.data is made["clump green"][0].data, "plants of one look share a mesh")
own = plants.clump("SW_smoke_own", (3, 20, LEVEL), 0, "green", 0.5, leaf="#c3c9c2", flower="cream")
slots = {p.material_index for p in own.data.polygons}
check(own.data is not again.data and slots == {0, 1}, "own colours: a mesh and a slot of their own")
tall = plants.clump("SW_smoke_tall", (6, 20, LEVEL), 0, "cone", 4.0, width=1.5)
check(len(tall.data.polygons) > 600, "a tall plant has more twigs")
bpy.context.view_layer.update()
check(abs(tall.dimensions.x - 1.5) < 0.25, f"a plant as wide as asked: {tall.dimensions.x:.2f} m")

# The Kasser terrace: floor, stair and ramp are at the level a walker is given, without a hole.
here = os.path.dirname(os.path.abspath(terrace.__file__))
with open(os.path.join(here, "footprint.json")) as f:
    plan = json.load(f)["buildings"][0]
floor, stair = terrace_model.build(plan, "SW_smoke_terrace")[:2]
verts, faces = [], []
for ob in (floor, stair):
    faces += [[len(verts) + i for i in f.vertices] for f in ob.data.polygons]
    verts += [v.co.copy() for v in ob.data.vertices]
tree, ring = BVHTree.FromPolygons(verts, faces), terrace.opening(plan)
s0, u0, s1, u1 = geom.bounds(ring)
tried, off = 0, []
for i in range(int((s1 - s0) / 0.23)):
    for j in range(int((u1 - u0) / 0.23)):
        s, u = s0 + 0.23 * i + 0.011, u0 + 0.23 * j + 0.013
        z = terrace.level(plan, s, u)
        if z is None or not geom.inside(ring, s, u):
            continue
        hit, normal, _, _ = tree.ray_cast((*terrace.place(plan, s, u), z + 1.0), (0, 0, -1))
        tried += 1
        if hit is None or abs(hit.z - z) > 0.012 or normal.z < 0.9:
            off.append((round(s, 2), round(u, 2)))
some = f"{len(off)} of {tried} places off: {off[:5]}"  # a few rays fall on the edge of a step
check(tried > 3000 and len(off) < tried / 200, f"terrace: {some}")

# A mesh over many export squares is cut at them, and no piece keeps a loose point of the far end:
# it would stretch the piece's box over the squares between, and the export files it by that box.
long_mesh = bpy.data.meshes.new("Long bed")
strip = [(x, y, 0.0) for y in range(0, 481, 4) for x in (10.0, 14.0)]
quads = [(i, i + 1, i + 3, i + 2) for i in range(0, len(strip) - 2, 2)]
loose = [(10.0, 1200.0, 0.0), (14.0, 1200.0, 0.0)]
long_mesh.from_pydata([*strip, *loose], [(len(strip), len(strip) + 1)], quads)
long_bed = bpy.data.objects.new("Long bed_UNVERIFIED", long_mesh)
scene.collection.objects.link(long_bed)
pieces = scripted_build.split_cells(long_bed)
bpy.context.view_layer.update()
spans = [max(c[1] for c in p.bound_box) - min(c[1] for c in p.bound_box) for p in pieces]
whole = len(pieces) == 3 and max(spans) <= layout.TILE + 4
check(whole, f"a long mesh is cut at the squares: {spans}")
for piece in pieces:
    bpy.data.objects.remove(piece)

# Camera, light, tiny Cycles CPU render.
cam_data = bpy.data.cameras.new("Cam")
cam = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam)
cam.location = (14, -14, 10)
cam.rotation_euler = (math.radians(60), 0, math.radians(45))
scene.camera = cam
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 3.0  # soft light
scene.collection.objects.link(sun)
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 4
scene.render.resolution_x = 160
scene.render.resolution_y = 90
scene.render.filepath = os.path.join(OUT, "smoke.png")
bpy.ops.render.render(write_still=True)
check(os.path.getsize(scene.render.filepath) > 0, "render written")

glb = os.path.join(OUT, "smoke.glb")
bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB")
check(os.path.getsize(glb) > 0, "GLB exported")

print(f"Blender {bpy.app.version_string}: {len(failures)} failure(s)")
sys.exit(1 if failures else 0)
