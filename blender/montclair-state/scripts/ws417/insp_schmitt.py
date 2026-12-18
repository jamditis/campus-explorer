import bpy
from mathutils import Vector

print("=== SCHMITT OBJECTS ===")
for ob in sorted(bpy.data.objects, key=lambda o: o.name):
    if ob.type != 'MESH': continue
    if 'schmitt' in ob.name.lower() or ob.name.startswith(('OG_', 'OH_', 'OI_', 'ON_')):
        bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
        xs = [v.x for v in bb]; ys = [v.y for v in bb]; zs = [v.z for v in bb]
        mats = [m.name if m else None for m in ob.data.materials]
        print(f"  {ob.name}: hide={ob.hide_viewport}/{ob.hide_render} polys={len(ob.data.polygons)} x=[{min(xs):.2f},{max(xs):.2f}] y=[{min(ys):.2f},{max(ys):.2f}] z=[{min(zs):.2f},{max(zs):.2f}] mats={mats}")

ob = bpy.data.objects.get("Schmitt Hall roof (LiDAR)")
if ob:
    me = ob.data
    mw = ob.matrix_world
    print("\n=== Schmitt Hall roof (LiDAR) DETAILS ===")
    print("  matrix_world:", mw)
    print("  attrs:", [(a.name, a.domain, a.data_type) for a in me.attributes])
    # material breakdown
    mc = {}
    for p in me.polygons:
        mc[p.material_index] = mc.get(p.material_index, 0) + 1
    print("  mat_counts:", mc)
    # Z histogram of mat 0 verts
    zs = sorted([(mw @ v.co).z for v in me.vertices])
    print(f"  vert Z: min={zs[0]:.3f} p10={zs[len(zs)//10]:.3f} p50={zs[len(zs)//2]:.3f} p90={zs[len(zs)*9//10]:.3f} max={zs[-1]:.3f}")
    # Inspect steep / dark / flat faces on mat 0
    mw3 = mw.to_3x3()
    flat = 0; sloped = 0; steep = 0
    for p in me.polygons:
        if p.material_index == 0:
            nz = (mw3 @ p.normal).normalized().z
            if nz >= 0.95: flat += 1
            elif nz >= 0.25: sloped += 1
            else: steep += 1
    print(f"  mat0 normals: flat={flat} sloped={sloped} steep={steep}")
    # Inspect roofc attribute on mat 0
    rc = me.attributes.get("roofc")
    if rc:
        # check red vs grey values
        reds = 0; greys = 0
        for p in me.polygons:
            if p.material_index == 0:
                nz = (mw3 @ p.normal).normalized().z
                if 0.25 <= nz < 0.95:
                    # sample first vert or loop
                    idx = p.vertices[0] if rc.domain == 'POINT' else p.loop_indices[0]
                    c = rc.data[idx].color
                    if c[0] - c[2] > 0.08: reds += 1
                    else: greys += 1
        print(f"  sloped mat0 roofc: red-ish={reds} grey-ish={greys} (domain={rc.domain})")
