"""Close the shell doorways that only the removed rough interiors filled (sbx-cenorth, Dec. 19, 2026).

Goes with the patch n1_close_rough_interiors.patch, which drops the generated interiors of the Student Center and
the School of Nursing (Partridge Hall). Their entrance doors came from the interior tiles, so without them each
doorway the main model cut for them showed the hollow shell and the lawn inside it. Each doorway gets one dark
glass pane 0.25 m inside the facade line, wider and taller than the opening, so it shows only through the doorway
(the wall hides the rest). The Student Center's south doorway is closed by n1 (FNORTH1).
Entrance points, levels and facade directions come from the removed interior.json files (campus accessibility map
2026-08-26; their nearest outline edge). Pane size is UNVERIFIED.
"""
import bpy
import bmesh
from mathutils import Vector

TAG = "FNORTH4"
GLASS = "North_SC_glass_dark_tint"
# name, entrance point (x, y), facade direction, inward normal, floor z, collection of this object (exact name)
DOORS = [
    ("SC_N_entry_door_pane_UNVERIFIED", (-7.67, 333.28), (0.919, -0.394), (-0.394, -0.919), 140.78,
     "North_StudentCenter_facade_20261014t"),
    ("Partridge_E_entry_door_pane_UNVERIFIED", (-69.27, 262.7), (0.065, 0.998), (-0.998, 0.065), 140.15,
     "TX_Nursing_Partridge_Hall_massing_UNVERIFIED"),
    ("Partridge_W_entry_door_pane_UNVERIFIED", (-96.32, 265.05), (-0.063, -0.998), (0.998, -0.063), 140.15,
     "TX_Nursing_Partridge_Hall_massing_UNVERIFIED"),
]
HALF, HEIGHT, IN = 1.15, 2.6, 0.25

if GLASS not in bpy.data.materials:
    raise SystemExit(TAG + " missing material: " + GLASS)
for d in DOORS:
    if d[5] not in bpy.data.collections:
        raise SystemExit(TAG + " missing collection: " + d[5])
    if d[0] in bpy.data.objects:
        raise SystemExit(TAG + " already applied: " + d[0])

for name, at, u, n, floor, col in DOORS:
    u = Vector((u[0], u[1], 0.0)).normalized()
    c = Vector((at[0], at[1], 0.0)) + Vector((n[0], n[1], 0.0)) * IN
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    vs = [bm.verts.new(((c + u * s * HALF).x, (c + u * s * HALF).y, z))
          for s, z in ((-1, floor), (1, floor), (1, floor + HEIGHT), (-1, floor + HEIGHT))]
    bm.faces.new(vs)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials[GLASS])
    ob = bpy.data.objects.new(name, me)
    bpy.data.collections[col].objects.link(ob)
print(TAG, "closed", len(DOORS), "doorways:", ", ".join(d[0] for d in DOORS))
