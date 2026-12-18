import bpy, bmesh
from mathutils import Vector

O = Vector((5.04, 191.07, 0.0))
U = Vector((0.9188, -0.3947, 0.0)).normalized()
V = Vector((0.3947,  0.9188, 0.0)).normalized()
def uvz(p):
    d = Vector((p.x, p.y, 0.0)) - O
    return (d.dot(U), d.dot(V), p.z)

ob_r = bpy.data.objects["Center for Computing and Information Science roof (LiDAR)"]
mw = ob_r.matrix_world
me = ob_r.data

# Sample vertices of sloped roof faces (mi in 0,6,8,9) in key regions
print("=== SLOPED ROOF VERTEX Z PROFILE ===")
def stats(label, filt):
    pts = []
    for p in me.polygons:
        if p.material_index not in (0, 6, 8, 9): continue
        for vi in p.vertices:
            u, v, z = uvz(mw @ me.vertices[vi].co)
            if filt(u, v, z):
                pts.append((u, v, z))
    if not pts:
        print(f"  {label}: NONE")
        return
    print(f"  {label}: n={len(pts)} u=[{min(p[0] for p in pts):.2f},{max(p[0] for p in pts):.2f}] v=[{min(p[1] for p in pts):.2f},{max(p[1] for p in pts):.2f}] z=[{min(p[2] for p in pts):.2f},{max(p[2] for p in pts):.2f}]")

stats("S eave edge (u=0..15, v=7.5..9.5, z>150)", lambda u,v,z: 0<=u<=15 and 7.5<=v<=9.5 and z>150)
stats("S slope mid (u=0..15, v=9.5..14.5, z>150)", lambda u,v,z: 0<=u<=15 and 9.5<=v<=14.5 and z>150)
stats("SE corner eave (u=14..19, v=8..21, z>150)", lambda u,v,z: 14<=u<=19 and 8<=v<=21 and z>150)
stats("SW bay W edge (u=-12..-9, v=22..31, z>150)", lambda u,v,z: -12<=u<=-9 and 22<=v<=31 and z>150)
stats("SW bay S-diag (u=-9..-2, v=19..24, z>150)", lambda u,v,z: -9<=u<=-2 and 19<=v<=24 and z>150)
stats("SW bay N-diag (u=-10..-3, v=29..35, z>150)", lambda u,v,z: -10<=u<=-3 and 29<=v<=35 and z>150)
stats("W main eave (u=-4.5..-3.5, v=34..52, z>150)", lambda u,v,z: -4.5<=u<=-3.5 and 34<=v<=52 and z>150)
stats("W main top (u=-0.5..1.5, v=34..52, z>150)", lambda u,v,z: -0.5<=u<=1.5 and 34<=v<=52 and z>150)

# Check why there's a grey patch on SW roof in diag418_ccis_live_NW.jpg!
print("\n=== MAT-0 (Roof_tile_or_membrane) FACES IN S/SW/W (z > 152) ===")
m0 = []
for p in me.polygons:
    if p.material_index == 0:
        u, v, z = uvz(mw @ p.center)
        if z > 152:
            m0.append((u, v, z, (mw.to_3x3() @ p.normal).normalized().z))
print(f"  total mat-0 (z>152): {len(m0)}")
for label, filt in [
    ("u<0, v=8..24 (SW brick/south)", lambda u,v,z,nz: u<0 and 8<=v<=24),
    ("u=0..15, v=8..23 (South)", lambda u,v,z,nz: 0<=u<=15 and 8<=v<=23),
    ("u<1, v=23..52 (West)", lambda u,v,z,nz: u<1 and 23<=v<=52),
    ("u>1, v>23 (Interior/North)", lambda u,v,z,nz: u>=1 and v>23),
]:
    sub = [p for p in m0 if filt(*p)]
    if sub:
        print(f"    {label}: n={len(sub)} u=[{min(p[0] for p in sub):.2f},{max(p[0] for p in sub):.2f}] v=[{min(p[1] for p in sub):.2f},{max(p[1] for p in sub):.2f}] z=[{min(p[2] for p in sub):.2f},{max(p[2] for p in sub):.2f}] nz=[{min(p[3] for p in sub):.2f},{max(p[3] for p in sub):.2f}]")

# Check WS363_CCIS_ridge_break_cap_apex_rod_PH09_UNVERIFIED endpoints in UV!
ob363 = bpy.data.objects["WS363_CCIS_ridge_break_cap_apex_rod_PH09_UNVERIFIED"]
mw363 = ob363.matrix_world
pts363 = [uvz(mw363 @ v.co) for v in ob363.data.vertices]
# bin by v
for v0 in [8, 10, 12, 14, 16, 18, 20]:
    sub = [p for p in pts363 if v0 <= p[1] < v0+2]
    if sub:
        print(f"  WS363 v=[{v0},{v0+2}): u=[{min(p[0] for p in sub):.2f},{max(p[0] for p in sub):.2f}] z=[{min(p[2] for p in sub):.2f},{max(p[2] for p in sub):.2f}]")

# Check WS360_CCIS_E_bay_tall_group_hip_cross_roof_PH09_UNVERIFIED vertices in UV!
ob360 = bpy.data.objects["WS360_CCIS_E_bay_tall_group_hip_cross_roof_PH09_UNVERIFIED"]
mw360 = ob360.matrix_world
print("\n=== WS360 VERTICES ===")
for v in ob360.data.vertices:
    u, v_, z = uvz(mw360 @ v.co)
    print(f"  ({u:6.2f}, {v_:6.2f}, {z:6.2f})")

# Check exact z of CCIS walls top on S (v=8..11) and SW bay (u=-12..0, v=19..35)
ob_w = bpy.data.objects["Center for Computing and Information Science walls"]
mww = ob_w.matrix_world
print("\n=== WALLS TOP Z ON SOUTH (v=8..12) ===")
for v in ob_w.data.vertices:
    u, v_, z = uvz(mww @ v.co)
    if z > 152 and v_ < 12.5:
        print(f"  ({u:6.2f}, {v_:6.2f}, {z:6.2f})")
