"""Café Diem storefront (Sprague Library, a closed building): glass that reads as a storefront, nothing grey behind it
(sbx-cesouth, Dec. 19; coordinator ruling: shut and solid, real door leaves, glazing and a frame).

Fault (eye level from the terrace and the path): behind the 31 m storefront glass (its mullions are in its own
texture) a grey back wall, a grey cabinet and a counter, which read as grey boxes. Sprague has no interior (#497), so the glass shows a
calm dark room. Photo: ce-refs/campus-refs/sprague-library/msu-cafe-terrace-with-red-umbrellas-at-the-entrance-msu-2019.jpg
(dark bronze storefront frames, a glazed double door, the canopy's slanted grey columns in front).

Edits named objects only:
- removes `CafeDiem interior back wall (UNVERIFIED)`, `cz_CafeDiem back cabinet (UNVERIFIED)`,
  `cz_CafeDiem counter front (183b-d; pos/size UNVERIFIED)`, `cz_CafeDiem counter top (UNVERIFIED)`;
- new `SW_CafeDiem_storefront_backing`: one dark matte plane 0.6 m behind the glass, the full size of the pane.
The vestibule (`db_CafeDiem vestibule ...`: frame, glass, pulls) stays; it is the door.
Run: blender -b <model>.blend --python cafe_diem_storefront.py -- [--save out.blend]
"""
import sys
import bpy
from mathutils import Vector

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ob = bpy.data.objects
GLASS = "CafeDiem glass east (curtain UNVERIFIED)"
GONE = ["CafeDiem interior back wall (UNVERIFIED)", "cz_CafeDiem back cabinet (UNVERIFIED)",
        "cz_CafeDiem counter front (183b-d; pos/size UNVERIFIED)", "cz_CafeDiem counter top (UNVERIFIED)"]

glass = ob[GLASS]
for n in GONE:
    if n in ob:
        bpy.data.objects.remove(ob[n], do_unlink=True)
    else:
        print("MISSING", n)

mw = glass.matrix_world
vs = [mw @ v.co for v in glass.data.vertices]
assert len(vs) == 4, f"{GLASS}: expected one quad, found {len(vs)} vertices"
z0 = min(v.z for v in vs); z1 = max(v.z for v in vs)
low = sorted(vs, key=lambda v: v.z)[:2]
a, b = low[0].xy, low[1].xy
u = (b - a); L = u.length; u = u / L
n = Vector((-u.y, u.x))
# inward: toward the building's middle (Sprague lies west of this face)
if n.x > 0:
    n = -n
print(f"DIEM pane {L:.1f} m long, {z1 - z0:.2f} m tall")

dark = bpy.data.materials.get("SW_closed_interior_dark") or bpy.data.materials.new("SW_closed_interior_dark")
dark.use_nodes = True
bsdf = dark.node_tree.nodes.get("Principled BSDF")
bsdf.inputs["Base Color"].default_value = (0.022, 0.020, 0.019, 1)
bsdf.inputs["Roughness"].default_value = 0.85
p = [a + n * 0.6, b + n * 0.6]
bm_ = bpy.data.meshes.new("SW_CafeDiem_storefront_backing")
bm_.from_pydata([(p[0].x, p[0].y, z0), (p[1].x, p[1].y, z0), (p[1].x, p[1].y, z1), (p[0].x, p[0].y, z1)], [], [(0, 1, 2, 3)])
bm_.materials.append(dark); bm_.update()
bo = bpy.data.objects.new("SW_CafeDiem_storefront_backing", bm_)
# face the terrace (outward, -n)
bm_.polygons[0].normal_update() if hasattr(bm_.polygons[0], "normal_update") else None
if (bm_.polygons[0].normal.xy).dot(n) > 0:
    bm_.flip_normals()
for c in glass.users_collection:
    c.objects.link(bo)
print(f"DIEM backing 1 quad, removed {len(GONE)} interior pieces")

if "--save" in ARGS:
    bpy.ops.wm.save_as_mainfile(filepath=ARGS[ARGS.index("--save") + 1], copy=True)
