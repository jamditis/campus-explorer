import bpy, math
from mathutils import Vector

# 1. Check scene custom properties / georef
print("=== SCENE KEYS ===")
for k in bpy.context.scene.keys():
    v = bpy.context.scene[k]
    if isinstance(v, (int, float, str)):
        print(f"  {k}: {v}")

# 2. Issue #347: KX_drive_apron and WS215_RHD_SE_sidewalk
print("\n=== ISSUE 347 OBJECTS ===")
for name in ["KX_drive_apron", "WS215_RHD_SE_sidewalk"]:
    ob = bpy.data.objects.get(name)
    if not ob:
        print(f"  {name}: NOT FOUND")
        continue
    me = ob.data
    mats = [m.name if m else None for m in me.materials]
    print(f"  {name}: verts={len(me.vertices)} polys={len(me.polygons)} mats={mats}")
    mw = ob.matrix_world
    for i, m in enumerate(mats):
        if m and "yellow" in m.lower():
            ps = [p for p in me.polygons if p.material_index == i]
            vert_p = [p for p in ps if abs((mw.to_3x3() @ p.normal).normalized().z) < 0.5]
            zs = [ (mw @ me.vertices[v].co).z for p in ps for v in p.vertices ]
            print(f"    mat[{i}]={m}: total={len(ps)}, near-vertical={len(vert_p)}, z=[{min(zs):.3f}, {max(zs):.3f}]")
            for p in vert_p[:10]:
                c = mw @ p.center
                n = (mw.to_3x3() @ p.normal).normalized()
                pzs = [(mw @ me.vertices[v].co).z for v in p.vertices]
                print(f"      poly {p.index}: c=({c.x:.2f},{c.y:.2f},{c.z:.2f}) n=({n.x:.2f},{n.y:.2f},{n.z:.2f}) z=[{min(pzs):.2f},{max(pzs):.2f}] area={p.area:.3f}")

# 3. Issue #313: Find free-standing stairs near Student Center / Cole Hall / Kasser plaza
# Model origin is around CCOM/Morehead (~40.8615, -74.1977 or similar). Let's list all stair objects!
print("\n=== STAIR OBJECTS IN SCENE ===")
stairs = []
for ob in bpy.data.objects:
    if ob.type == 'MESH' and any(w in ob.name.lower() for w in ['stair', 'step', 'ramp']):
        bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
        cx = sum(v.x for v in bb)/8
        cy = sum(v.y for v in bb)/8
        cz = sum(v.z for v in bb)/8
        # Check if near z ~ 130-140 (issue 313 camera is 134.1m, 40.85932 N, 74.19941 W)
        if 125 <= cz <= 145:
            stairs.append((ob.name, cx, cy, cz, len(ob.data.polygons)))
for s in sorted(stairs, key=lambda x: (round(x[1],-1), round(x[2],-1))):
    if s[1] < -50 or s[2] < -100: # south/west plaza area (Cole Hall / Kasser / University Hall)
        print(f"  {s[0]}: center=({s[1]:.1f}, {s[2]:.1f}, {s[3]:.1f}) polys={s[4]}")

# 4. Issue #348: Student Center north approach (-7.9, 334.1)
print("\n=== ISSUE 348 OBJECTS NEAR (-7.9, 334.1) ===")
for ob in bpy.data.objects:
    if ob.type == 'MESH' and ('student' in ob.name.lower() or 'sc_' in ob.name.lower() or 'rz2' in ob.name.lower()):
        bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
        xs = [v.x for v in bb]; ys = [v.y for v in bb]; zs = [v.z for v in bb]
        if min(xs) <= -5 and max(xs) >= -15 and min(ys) <= 345 and max(ys) >= 325:
            print(f"  {ob.name}: x=[{min(xs):.1f},{max(xs):.1f}] y=[{min(ys):.1f},{max(ys):.1f}] z=[{min(zs):.1f},{max(zs):.1f}] polys={len(ob.data.polygons)}")

# 5. Issue #419: Scanned roofs with grey/tile mats
print("\n=== ISSUE 419 SCANNED ROOFS ===")
for kw in ['Life Hall', 'Schmitt', 'CELS', 'Finley', 'Calcia', 'Feliciano', 'Speech', 'Communication', 'CCOM', 'SCM']:
    for ob in bpy.data.objects:
        if ob.type == 'MESH' and kw.lower() in ob.name.lower() and 'roof' in ob.name.lower():
            mats = [m.name if m else None for m in ob.data.materials]
            print(f"  {ob.name}: polys={len(ob.data.polygons)} mats={mats}")
