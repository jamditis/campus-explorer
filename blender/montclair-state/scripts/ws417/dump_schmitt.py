import bpy, json
from mathutils import Vector

data = {}
for name in [
    "Schmitt Hall roof (LiDAR)",
    "Schmitt Hall walls",
    "OG_Schmitt_roof_membrane_deck",
    "OG_Schmitt_mansard_coping_cap",
    "OI_Schmitt_pavilion_hip_roof_tile",
    "WS324_Schmitt_CCIS_link_roof_membrane_white_ORTHO",
    "ON_Schmitt_low_block_wall_infill_to_roof_UNVERIFIED",
]:
    ob = bpy.data.objects.get(name)
    if not ob:
        # try substring match
        matches = [o for o in bpy.data.objects if name.lower() in o.name.lower()]
        ob = matches[0] if matches else None
    if not ob:
        print("MISSING:", name)
        continue
    me = ob.data
    mw = ob.matrix_world
    verts = [(mw @ v.co) for v in me.vertices]
    polys = [(list(p.vertices), p.material_index) for p in me.polygons]
    data[ob.name] = {
        "v": [[round(v.x, 4), round(v.y, 4), round(v.z, 4)] for v in verts],
        "f": polys,
        "mats": [m.name if m else None for m in me.materials],
    }
    xs = [v.x for v in verts]; ys = [v.y for v in verts]; zs = [v.z for v in verts]
    print(f"DUMPED {ob.name}: V={len(verts)} F={len(polys)} x=[{min(xs):.2f},{max(xs):.2f}] y=[{min(ys):.2f},{max(ys):.2f}] z=[{min(zs):.2f},{max(zs):.2f}]")

# Also list any wall objects near Schmitt
print("\n=== OTHER OBJECTS OVERLAPPING SCHMITT ROOF (z>144) ===")
for ob in sorted(bpy.data.objects, key=lambda o: o.name):
    if ob.type != 'MESH' or ob.hide_viewport or ob.hide_render: continue
    bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    xs = [v.x for v in bb]; ys = [v.y for v in bb]; zs = [v.z for v in bb]
    if max(xs) >= -30 and min(xs) <= 25 and max(ys) >= 108 and min(ys) <= 195 and max(zs) >= 145:
        if ob.name not in data:
            print(f"  {ob.name}: x=[{min(xs):.1f},{max(xs):.1f}] y=[{min(ys):.1f},{max(ys):.1f}] z=[{min(zs):.1f},{max(zs):.1f}] polys={len(ob.data.polygons)}")

with open("/workspace/nj-scenes/montclair-state/scripts/ws417/schmitt_dump.json", "w") as fp:
    json.dump(data, fp)
print("WROTE schmitt_dump.json")
