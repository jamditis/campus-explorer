import bpy
from mathutils import Vector

print("=== ALL LIDAR ROOF OBJECTS ===")
for ob in sorted(bpy.data.objects, key=lambda o: o.name):
    if ob.type != 'MESH': continue
    if 'roof' in ob.name.lower() and ('lidar' in ob.name.lower() or 'dsm' in ob.name.lower()):
        me = ob.data
        bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
        xs = [v.x for v in bb]; ys = [v.y for v in bb]; zs = [v.z for v in bb]
        mats = [m.name if m else None for m in me.materials]
        mat_counts = {}
        for p in me.polygons:
            mat_counts[p.material_index] = mat_counts.get(p.material_index, 0) + 1
        # Check how many sloped faces use mat 0 (Roof_tile_or_membrane) and touch roofc/red vs grey
        # Also check roofc attribute if present
        attrs = [a.name for a in me.attributes]
        # Count sloped faces (0.2 < nz < 0.96) on mat 0
        sloped_m0 = 0
        steep_m0 = 0
        mw3 = ob.matrix_world.to_3x3()
        for p in me.polygons:
            if p.material_index == 0:
                nz = (mw3 @ p.normal).normalized().z
                if 0.25 < nz < 0.95:
                    sloped_m0 += 1
                elif abs(nz) <= 0.25:
                    steep_m0 += 1
        print(f"  {ob.name}: polys={len(me.polygons)} sloped_m0={sloped_m0} steep_m0={steep_m0} bbox=({min(xs):.0f}..{max(xs):.0f}, {min(ys):.0f}..{max(ys):.0f}, {min(zs):.1f}..{max(zs):.1f}) mats={mats[:3]} attrs={attrs[:6]}")

# Check Issue #313: 40.85932 N, -74.19941 W -> approx dx = (-74.19941 - -74.1972)*84260 = -186.2, dy = (40.85932 - 40.8600)*111050 = -75.5
print("\n=== OBJECTS NEAR (-186, -75) [ISSUE 313] ===")
for ob in bpy.data.objects:
    if ob.type != 'MESH' or ob.hide_viewport or ob.hide_render: continue
    bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    xs = [v.x for v in bb]; ys = [v.y for v in bb]; zs = [v.z for v in bb]
    if min(xs) <= -165 and max(xs) >= -205 and min(ys) <= -55 and max(ys) >= -95 and max(zs) > 125 and min(zs) < 140:
        if any(w in ob.name.lower() for w in ['stair', 'step', 'ramp', 'rail', 'slab', 'landing', 'plaza']):
            print(f"  {ob.name}: x=[{min(xs):.1f},{max(xs):.1f}] y=[{min(ys):.1f},{max(ys):.1f}] z=[{min(zs):.1f},{max(zs):.1f}] polys={len(ob.data.polygons)}")
