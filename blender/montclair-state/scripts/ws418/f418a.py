# ws418 (f418a): Rebuild CCIS south/west crumpled LiDAR red-tile roof & crooked WS365 deck
# as clean building-aligned planar architectural geometry matching 2020 NJ ortho and existing eaves.
# Fixes:
#   1. Rebuilds WS365_CCIS_flat_roof_deck_ORTHO_UNVERIFIED from a crooked 22-deg world-aligned
#      rectangle into a clean building-aligned UV flat membrane deck (u=0.30..11.10, v=14.50..22.70,
#      plus west parapet bridge u=0.30..1.25, v=22.70..52.00, z=156.96 m) with uniform 0.25 m
#      light-grey coping along the S, W, and E deck edges, joining WS377 & WS369 seamlessly and
#      closing the NW roof-well corner gap.
#   2. Removes 184 stray/buried red LiDAR roof triangles over the Schmitt-CCIS skybridge link
#      (z ~ 146.17..146.65 m) and replaces all crumpled LiDAR sloped roof faces on CCIS south, SE,
#      SW-bay, and west mansard slopes with crisp, flat-shaded planar red terracotta tile slopes
#      (WS363_CCIS_roof_tile_ring, uniform terracotta roofc, zero grey patches for Issue #419;
#      exact bay hip/slope geometry UNVERIFIED, footprint verified against 2020 NJ ortho & eaves).
#   3. Clamps coarse LiDAR top vertices of 'Center for Computing and Information Science walls'
#      along the west angled bay (z > 154.20 m) down to 154.20 m to match QF_CCIS_stucco_skin
#      and eliminate wall-top poke-through along the bay eave.
import bpy, bmesh
from mathutils import Vector

O = Vector((5.04, 191.07, 0.0))
U = Vector((0.9188, -0.3947, 0.0)).normalized()
V = Vector((0.3947,  0.9188, 0.0)).normalized()

def W(u, v, z):
    return O + U * u + V * v + Vector((0.0, 0.0, z))

def uvz(p):
    d = Vector((p.x, p.y, 0.0)) - O
    return (d.dot(U), d.dot(V), p.z)

# --- 1. Rebuild WS365_CCIS_flat_roof_deck_ORTHO_UNVERIFIED (building-aligned UV deck + coping) ---
deck_ob = bpy.data.objects.get("WS365_CCIS_flat_roof_deck_ORTHO_UNVERIFIED")
assert deck_ob is not None, "Missing WS365_CCIS_flat_roof_deck_ORTHO_UNVERIFIED"
inv_d = deck_ob.matrix_world.inverted()
def Wd(u, v, z): return inv_d @ W(u, v, z)

bm = bmesh.new()
Z_DECK = 156.96
f_main = bm.faces.new([
    bm.verts.new(Wd(0.30, 14.50, Z_DECK)),
    bm.verts.new(Wd(11.10, 14.50, Z_DECK)),
    bm.verts.new(Wd(11.10, 22.70, Z_DECK)),
    bm.verts.new(Wd(0.30, 22.70, Z_DECK)),
])
f_main.material_index = 0
f_main.smooth = False

f_strip = bm.faces.new([
    bm.verts.new(Wd(0.30, 22.70, Z_DECK)),
    bm.verts.new(Wd(1.25, 22.70, Z_DECK)),
    bm.verts.new(Wd(1.25, 52.00, Z_DECK)),
    bm.verts.new(Wd(0.30, 52.00, Z_DECK)),
])
f_strip.material_index = 0
f_strip.smooth = False

def add_box(u0, u1, v0, v1, z0, z1, mi):
    vs = [
        bm.verts.new(Wd(u0, v0, z0)), bm.verts.new(Wd(u1, v0, z0)),
        bm.verts.new(Wd(u1, v1, z0)), bm.verts.new(Wd(u0, v1, z0)),
        bm.verts.new(Wd(u0, v0, z1)), bm.verts.new(Wd(u1, v0, z1)),
        bm.verts.new(Wd(u1, v1, z1)), bm.verts.new(Wd(u0, v1, z1)),
    ]
    quads = [
        (4, 5, 6, 7), (3, 2, 1, 0),
        (0, 1, 5, 4), (1, 2, 6, 5),
        (2, 3, 7, 6), (3, 0, 4, 7),
    ]
    for q in quads:
        f = bm.faces.new([vs[i] for i in q])
        f.material_index = mi
        f.smooth = False

add_box(0.30, 0.55, 14.50, 25.35, 156.80, 157.04, 1)
add_box(0.55, 11.10, 14.50, 14.75, 156.80, 157.04, 1)
add_box(10.85, 11.10, 14.75, 22.70, 156.80, 157.04, 1)

bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
for f in bm.faces:
    if f.material_index == 0 and f.normal.z < 0:
        f.normal_flip()
bm.to_mesh(deck_ob.data)
bm.free()
deck_ob.data.update()
print(f"F418 deck rebuilt: V={len(deck_ob.data.vertices)} F={len(deck_ob.data.polygons)}")

# --- 2. Rebuild crumpled LiDAR sloped roof faces on CCIS roof (LiDAR) ---
roof_ob = bpy.data.objects.get("Center for Computing and Information Science roof (LiDAR)")
assert roof_ob is not None, "Missing Center for Computing and Information Science roof (LiDAR)"
me = roof_ob.data
mw = roof_ob.matrix_world
inv_r = mw.inverted()
def Wr(u, v, z): return inv_r @ W(u, v, z)

names = [m.name if m else None for m in me.materials]
MI_TILE = names.index("WS363_CCIS_roof_tile_ring")
SLOPE_MIS = {0, 6, 8, 9}

bm = bmesh.new()
bm.from_mesh(me)
bm.verts.ensure_lookup_table()
bm.faces.ensure_lookup_table()

del_link = []
del_slope = []
for f in bm.faces:
    if f.material_index not in SLOPE_MIS:
        continue
    c = mw @ f.calc_center_median()
    u, v, z = uvz(c)
    if z < 150.0 and v < 8.5:
        del_link.append(f)
        continue
    if z > 152.0 and (v < 23.0 or (u < 1.30 and v < 49.0)):
        del_slope.append(f)

bmesh.ops.delete(bm, geom=del_link + del_slope, context='FACES')
orphans = [v for v in bm.verts if not v.link_faces]
if orphans:
    bmesh.ops.delete(bm, geom=orphans, context='VERTS')

new_faces = []
def add_slope(pts_uvz):
    vs = [bm.verts.new(Wr(u, v, z)) for (u, v, z) in pts_uvz]
    f = bm.faces.new(vs)
    f.material_index = MI_TILE
    f.smooth = False
    new_faces.append(f)
    return f

Z_TOP = 156.92
Z_SEAVE = 154.38
Z_EEAVE = 154.82
Z_WEAVE = 154.30
Z_BAY_EAVE = 154.30

# S1: South main hip slope
add_slope([
    (0.03,  8.05, Z_SEAVE),
    (14.32, 8.05, Z_SEAVE),
    (11.10, 14.50, Z_TOP),
    (0.30,  14.50, Z_TOP),
])

# S2a: SE hip corner triangle
add_slope([
    (14.32, 8.05, Z_SEAVE),
    (17.55, 8.82, 154.78),
    (11.10, 14.50, Z_TOP),
])

# S2b: SE east eave transition behind WS362
add_slope([
    (17.55, 8.82, 154.78),
    (18.55, 9.08, Z_EEAVE),
    (18.55, 16.15, Z_EEAVE),
    (11.10, 16.15, Z_TOP),
    (11.10, 14.50, Z_TOP),
])

# S3a: East slope behind WS360 cross-hip and connector to WS374
add_slope([
    (18.55, 16.15, Z_EEAVE),
    (18.68, 20.29, 154.72),
    (18.68, 23.05, 154.60),
    (12.55, 23.05, Z_TOP),
    (11.10, 22.70, Z_TOP),
    (11.10, 16.15, Z_TOP),
])

# W1: SW slope tucking cleanly down to the brick tower parapet
add_slope([
    (0.03, 8.05, Z_SEAVE),
    (0.30, 14.50, Z_TOP),
    (0.30, 22.50, Z_TOP),
    (0.00, 22.50, 154.62),
    (0.00, 8.05, 154.62),
])

# W2: West projecting angled bay hip roof (horizontal eave at 154.30 m matching west mansard)
add_slope([
    (0.00,  22.50, 154.62),
    (-8.56, 22.50, Z_BAY_EAVE),
    (0.30,  22.50, Z_TOP),
])
add_slope([
    (-8.56,  22.50, Z_BAY_EAVE),
    (-11.32, 24.25, Z_BAY_EAVE),
    (0.30,   24.25, Z_TOP),
    (0.30,   22.50, Z_TOP),
])
add_slope([
    (-11.32, 24.25, Z_BAY_EAVE),
    (-11.42, 29.09, Z_BAY_EAVE),
    (0.30,   29.09, Z_TOP),
    (0.30,   24.25, Z_TOP),
])
add_slope([
    (-11.42, 29.09, Z_BAY_EAVE),
    (-4.30,  34.62, Z_WEAVE),
    (0.30,   34.62, Z_TOP),
    (0.30,   29.09, Z_TOP),
])

# W3: West main mansard slope (extended to v=52.00 to tuck cleanly into WS368 north hip)
add_slope([
    (-4.30, 34.62, Z_WEAVE),
    (-4.30, 52.00, Z_WEAVE),
    (0.30,  52.00, Z_TOP),
    (0.30,  34.62, Z_TOP),
])

bmesh.ops.recalc_face_normals(bm, faces=new_faces)
for f in new_faces:
    wn = (mw.to_3x3() @ f.normal).normalized()
    if wn.z < 0:
        f.normal_flip()

bm.to_mesh(me)
bm.free()
me.update()

if "roofc" in me.attributes:
    rc = me.attributes["roofc"]
    TILE_COL = (0.2991, 0.1950, 0.1395, 1.0)
    tile_vids = set()
    for p in me.polygons:
        if p.material_index == MI_TILE:
            for vi in p.vertices:
                tile_vids.add(vi)
    for vi in tile_vids:
        rc.data[vi].color = TILE_COL
me.update()

# --- 3. Clamp coarse LiDAR wall top verts on CCIS bay to prevent eave poke-through ---
walls_ob = bpy.data.objects.get("Center for Computing and Information Science walls")
clamped = 0
if walls_ob is not None:
    wmw = walls_ob.matrix_world
    winv = wmw.inverted()
    for vtx in walls_ob.data.vertices:
        wp = wmw @ vtx.co
        u, v, z = uvz(wp)
        if -12.0 < u < -3.8 and 22.0 < v < 35.2 and z > 154.20:
            vtx.co = winv @ Vector((wp.x, wp.y, 154.20))
            clamped += 1
    walls_ob.data.update()

print(f"F418 CCIS roof rebuilt: del_link={len(del_link)} del_slope={len(del_slope)} added={len(new_faces)} total_F={len(me.polygons)} clamped_wall_v={clamped}")
