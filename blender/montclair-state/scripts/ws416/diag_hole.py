import bpy, mathutils

# Print exact Z and normal of Life Hall roof (LiDAR) on a 4m grid in x=12..60, y=4..64
o = bpy.data.objects["Life Hall roof (LiDAR)"]
mw = o.matrix_world
mwi = mw.inverted()
n3 = mw.to_3x3()

print("Life Hall roof (LiDAR) raycast (Z / nz / mat_idx) in x=12..56, y=4..64:")
hdr = "      " + "".join(f"{x:7d}" for x in range(12, 60, 4))
print(hdr)
for y in range(64, 0, -4):
    row = f"y={y:3d}:"
    for x in range(12, 60, 4):
        orig = mwi @ mathutils.Vector((x, y, 200.0))
        dire = (mwi.to_3x3() @ mathutils.Vector((0, 0, -1))).normalized()
        ok, loc, norm, idx = o.ray_cast(orig, dire)
        if ok:
            wz = (mw @ loc).z
            wnz = (n3 @ norm).normalized().z
            mi = o.data.polygons[idx].material_index
            row += f" {wz:5.1f}{'+' if wnz>0 else '-'}"
        else:
            row += "    .  "
    print(row)

# Also check if there is ANY hole in Life Hall roof (LiDAR) or School of Communication and Media roof (LiDAR)
# Wait: what is the Z of Terrain_LiDAR_DTM_1m in x=20..56, y=4..60?
t = bpy.data.objects.get("Terrain_LiDAR_DTM_1m")
if t:
    print("\nTerrain_LiDAR_DTM_1m bbox:", [(round(min(v[i] for v in t.bound_box),1), round(max(v[i] for v in t.bound_box),1)) for i in range(3)])
