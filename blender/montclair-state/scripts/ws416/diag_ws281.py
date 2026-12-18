import bpy, mathutils
import numpy as np

for name in [
    "WS281_LifeHall_low_roof_141.30_LiDAR",
    "WS281_LifeHall_hip_step_walls_cornice_UNVERIFIED",
    "WS281_LifeHall_low_roof_rail_yellow_UNVERIFIED",
]:
    o = bpy.data.objects.get(name)
    if not o:
        print(name, "NOT FOUND")
        continue
    cols = [(c.name, c.hide_render, c.hide_viewport) for c in o.users_collection]
    print(f"=== {name} ===")
    print("  hide_render:", o.hide_render, "hide_viewport:", o.hide_viewport, "cols:", cols)
    print("  polys:", len(o.data.polygons), "verts:", len(o.data.vertices))
    for i, p in enumerate(o.data.polygons[:10]):
        c = o.matrix_world @ p.center
        n = (o.matrix_world.to_3x3() @ p.normal).normalized()
        m = o.data.materials[p.material_index].name if p.material_index < len(o.data.materials) and o.data.materials[p.material_index] else None
        print(f"  poly {i}: center=({c.x:.2f},{c.y:.2f},{c.z:.2f}) norm=({n.x:.2f},{n.y:.2f},{n.z:.2f}) area={p.area:.2f} mat={m}")

# Check what the scattered fragments around the curved edge of the hole are!
print("\n=== OBJECTS WITH SMALL/SCATTERED POLYS AROUND CURVED EDGE x=28..48 y=6..36 z=145..149 ===")
for o in bpy.data.objects:
    if o.type != "MESH" or o.hide_render: continue
    bb = [o.matrix_world @ mathutils.Vector(c) for c in o.bound_box]
    if max(v.x for v in bb) < 28 or min(v.x for v in bb) > 48: continue
    if max(v.y for v in bb) < 6 or min(v.y for v in bb) > 36: continue
    if max(v.z for v in bb) < 144 or min(v.z for v in bb) > 151: continue
    if (max(v.x for v in bb) - min(v.x for v in bb)) > 200: continue
    cnt = 0; zmin, zmax = 999, -999
    for p in o.data.polygons:
        c = o.matrix_world @ p.center
        if 28 <= c.x <= 48 and 6 <= c.y <= 36 and 144 <= c.z <= 150:
            cnt += 1
            zmin = min(zmin, c.z); zmax = max(zmax, c.z)
    if cnt:
        print(f"  {o.name}: {cnt} polys, z={zmin:.2f}..{zmax:.2f}")

# Check dsm_1m.npy in x=20..56, y=4..40 (2m step)
dsm = np.load("data/dsm_1m.npy")
print("\n=== dsm_1m.npy shape:", dsm.shape, "===")
# Check how dsm_1m.npy is indexed (usually 500x500 for -250..250)
H, W = dsm.shape
if H == 500 and W == 500:
    print("DSM (m) for x=20..52, y=4..40 (step 4m):")
    print("      " + "".join(f"{x:6d}" for x in range(20, 56, 4)))
    for y in range(40, 0, -4):
        row = f"y={y:3d}:"
        for x in range(20, 56, 4):
            # check both y-orientations? Let's print row=250-y, col=x+250
            val = dsm[250 - y, x + 250]
            row += f" {val:5.1f}"
        print(row)
