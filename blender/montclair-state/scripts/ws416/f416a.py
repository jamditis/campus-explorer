# ws416 f416a: Close the L-shaped SE roof opening on 'Life Hall roof (LiDAR)' above
# WS281_LifeHall_hip_step_walls_cornice_UNVERIFIED (Issue #475, verified solid roof on 2020 NJ ortho),
# replace the crumpled east-wing SW corner slope with clean planar membrane slopes matching Life Hall's
# exact adjacent slope planes (z 145.34 -> 147.742 m), and flatten the dotted-arc dimple vertices on
# the adjacent flat roof (z = 147.742 m). Exact slope geometry UNVERIFIED (matches ws402 Life Hall band).
import bpy, bmesh
from mathutils import Vector

ro = bpy.data.objects["Life Hall roof (LiDAR)"]
me = ro.data
assert me.users == 1, f"Expected 1 user on {ro.name}, got {me.users}"
mw = ro.matrix_world
mwi = mw.inverted()

U = Vector((0.9777832367586061, -0.20961856290382183))
V = Vector((0.20961856290382183, 0.9777832367586061))

Z_EAVE = 145.35
Z_FLAT = 147.742
ROOFC_AVG = (0.8904, 0.8994, 0.7832, 0.0025)

def pt_in_poly_2d(px, py, poly):
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > py) != (yj > py)) and (px < (xj - xi) * (py - yi) / (yj - yi + 1e-12) + xi):
            inside = not inside
        j = i
    return inside

# Exact outer eave polyline (world XY) following Life Hall south eave, WS281 fascia top, and east-wing eave:
E_S0 = (22.80, 8.36)   # existing south eave (clean LiDAR match west of vent/bump)
E0   = (32.71, 5.43)   # SE corner of WS281 west fascia
E1   = (37.60, 25.54)  # inner L-corner of WS281 fascia
E2   = (41.61, 24.57)  # east end of WS281 north fascia
E3   = (46.68, 23.88)  # SE corner of Life Hall east wing
E4   = (50.58, 39.10)  # east-wing east eave (clean LiDAR match north of y~36 spike)

# Exact top-of-slope polyline (matching measured adjacent Life Hall slope planes, z = Z_FLAT):
T_S0 = (23.16, 11.77)  # measured south slope top at x~22.8
T0   = (30.21, 9.54)   # hip corner between south eave & WS281 west fascia
T1   = (35.10, 29.65)  # valley corner between WS281 west & north fascia
T3   = (44.08, 27.95)  # hip corner between east-wing south & east eaves
t_mid = 0.50
T2   = (T1[0] + t_mid * (T3[0] - T1[0]), T1[1] + t_mid * (T3[1] - T1[1]))
T4   = (47.14, 39.42)  # exact measured east slope top at y~39.1

# Inner flat-roof seal boundary (cleanly bridges into existing flat roof)
I0 = (22.50, 12.20)
I1 = (25.50, 33.50)
I2 = (35.50, 38.50)
I3 = (45.90, 39.50)

replace_poly = [E_S0, E0, E1, E2, E3, E4, T4, I3, I2, I1, I0, T_S0]

bm = bmesh.new()
bm.from_mesh(me)
bm.verts.ensure_lookup_table()
bm.faces.ensure_lookup_table()

# 1. Flatten dotted-arc dimples on adjacent flat roof
n_flat = 0
for v in bm.verts:
    w = mw @ v.co
    u = w.x * U.x + w.y * U.y
    vv = w.x * V.x + w.y * V.y
    if 21.0 <= u <= 41.0 and 12.0 <= vv <= 47.0 and 147.0 <= w.z < Z_FLAT:
        if not pt_in_poly_2d(w.x, w.y, replace_poly):
            if all(f.material_index == 0 for f in v.link_faces):
                w.z = Z_FLAT
                v.co = mwi @ w
                n_flat += 1

# 2. Delete existing crumpled/ragged mat-0 faces inside replace_poly
drop_faces = []
for f in bm.faces:
    if f.material_index != 0:
        continue
    c = mw @ f.calc_center_median()
    if pt_in_poly_2d(c.x, c.y, replace_poly):
        drop_faces.append(f)

n_drop = len(drop_faces)
if drop_faces:
    bmesh.ops.delete(bm, geom=drop_faces, context="FACES")

loose_v = [v for v in bm.verts if not v.link_faces]
if loose_v:
    bmesh.ops.delete(bm, geom=loose_v, context="VERTS")

# 3. Add clean watertight sloped band + flat-roof cap + 6mm-tucked overlap seal skirts on all join edges
verts_added = []
def add_v(xy, z):
    v = bm.verts.new(mwi @ Vector((xy[0], xy[1], z)))
    verts_added.append(v)
    return v

v_ES0 = add_v(E_S0, 145.34)
v_E0  = add_v(E0,   Z_EAVE)
v_E1  = add_v(E1,   Z_EAVE)
v_E2  = add_v(E2,   Z_EAVE)
v_E3  = add_v(E3,   145.34)
v_E4  = add_v(E4,   145.34)

v_TS0 = add_v(T_S0, Z_FLAT)
v_T0  = add_v(T0,   Z_FLAT)
v_T1  = add_v(T1,   Z_FLAT)
v_T2  = add_v(T2,   Z_FLAT)
v_T3  = add_v(T3,   Z_FLAT)
v_T4  = add_v(T4,   Z_FLAT)

v_I0  = add_v(I0, Z_FLAT)
v_I1  = add_v(I1, Z_FLAT)
v_I2  = add_v(I2, Z_FLAT)
v_I3  = add_v(I3, Z_FLAT)

S_ES0 = add_v((22.00, 8.54), 145.34 - 0.006)
S_TS0 = add_v((22.36, 11.95), Z_FLAT - 0.006)
S_E4  = add_v((50.79, 39.90), 145.34 - 0.006)
S_T4  = add_v((47.35, 40.22), Z_FLAT - 0.006)
S_I0  = add_v((21.70, 12.40), Z_FLAT - 0.006)
S_I1  = add_v((24.60, 34.20), Z_FLAT - 0.006)
S_I2  = add_v((35.50, 39.40), Z_FLAT - 0.006)
S_I3  = add_v((46.10, 40.30), Z_FLAT - 0.006)

new_quads = [
    (v_ES0, v_E0, v_T0, v_TS0),
    (v_E0,  v_E1, v_T1, v_T0),
    (v_E1,  v_E2, v_T2, v_T1),
    (v_E2,  v_E3, v_T3, v_T2),
    (v_E3,  v_E4, v_T4, v_T3),
    (v_TS0, v_T0, v_T1, v_I1, v_I0),
    (v_I1,  v_T1, v_T2, v_T3, v_T4, v_I3, v_I2),
    (S_ES0, v_ES0, v_TS0, S_TS0),
    (v_E4,  S_E4,  S_T4,  v_T4),
    (S_TS0, v_TS0, v_I0,  S_I0),
    (S_I0,  v_I0,  v_I1,  S_I1),
    (S_I1,  v_I1,  v_I2,  S_I2),
    (S_I2,  v_I2,  v_I3,  S_I3),
    (S_I3,  v_I3,  v_T4,  S_T4),
]

new_faces = []
for verts in new_quads:
    f = bm.faces.new(verts)
    f.material_index = 0
    f.smooth = False
    n = (mw.to_3x3() @ f.normal).normalized()
    if n.z < 0:
        f.normal_flip()
    new_faces.append(f)

bm.verts.index_update()
bm.faces.index_update()
bm.to_mesh(me)
bm.free()

rc = me.attributes.get("roofc")
if rc is not None:
    n_new_v = len(verts_added)
    for i in range(len(me.vertices) - n_new_v, len(me.vertices)):
        rc.data[i].color = ROOFC_AVG

er = me.attributes.get("em_ringforce")
if er is not None:
    for i in range(len(me.polygons) - len(new_faces), len(me.polygons)):
        er.data[i].value = 0.0

me.update()
ro["mx_note_ws416"] = f"SE L-shaped roof opening closed + east-wing SW corner rebuilt + {n_flat} flat dimples flattened (Issue #475, band UNVERIFIED)"
print(f"F416A: flattened={n_flat} dropped={n_drop} added_verts={len(verts_added)} added_faces={len(new_faces)} total_polys={len(me.polygons)}")
