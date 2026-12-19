# sbx-cemid: Partridge Hall's east front as in Joe's photo 20261201_113329 (east facade across the plaza): a
# ground-floor arcade of round arches under a red tile shed roof across the recessed centre, and a tall round-arched
# window at the centre above it. The arcade's bay count, arch sizes, depth and roof pitch are read from the photo and
# fitted to the model's recess: UNVERIFIED. Runs after cm_partridge.py.
#
# The east facade line (fitted to the WS26 window columns): x = -70.22 + 0.0645 (y - 236.5). Offsets below are in x
# from that line (east positive): the centre recess stands at -1.0 from y 245.5 to 267.0, the south bay at 0, the
# north bay at +0.75, and the three entrance porches reach +1.75 (all measured by ray casts on the ws424b copy).
import bpy, bmesh, math
from mathutils import Vector

TAG = "FCM_PARTRIDGE_FRONT"
MATS = {
    "wall": "WS25_Partridge_stucco_cream_JoePhoto",
    "tile": "PI_Feliciano_roof_tile_forced_UNVERIFIED",
    "soffit": "WS25_Partridge_soffit_burgundy_JoePhoto",
    "fascia": "WS25_Partridge_fascia_burgundy_JoePhoto",
    "glass": "WS26_Partridge_window_glass",
    "frame": "WS25_Partridge_window_frame_white_JoePhoto",
}
for k, n in MATS.items():
    if n not in bpy.data.materials:
        raise SystemExit(f"{TAG} ERROR missing material {n}")
for n in ("WS26_Partridge_infill_stucco_JoePhoto", "WS25_Partridge_hip_roof_E_tile_UNVERIFIED_pitch"):
    if n not in bpy.data.objects:
        raise SystemExit(f"{TAG} ERROR missing {n}")

def xl(y):
    return -70.22 + 0.0645 * (y - 236.5)

def P(y, off, z):
    return Vector((xl(y) + off, y, z))

Y0, Y1 = 245.5, 267.0          # the recessed centre
F, T = 2.2, 0.45               # arcade front offset and wall thickness
BASE = 138.2                   # below the plaza at the facade (138.3 to 138.6), so no gap at the pier feet
BAYS, PIER = 7, 0.6
SPRING = 141.4
OFF_W = -0.95                  # shed roof meets the recessed wall here
def roof_z(off):
    return 144.8 - (off - OFF_W) * 0.21
TOP = roof_z(F) - 0.12         # the front wall stops under the soffit

def obj(name, mats):
    if name in bpy.data.objects:
        raise SystemExit(f"{TAG} ERROR {name} exists already")
    me = bpy.data.meshes.new(name)
    o = bpy.data.objects.new(name, me)
    coll = bpy.data.objects["WS26_Partridge_infill_stucco_JoePhoto"].users_collection[0]
    coll.objects.link(o)
    for m in mats:
        me.materials.append(bpy.data.materials[MATS[m]])
    return o

def build(o, quads):
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    for pts, mi in quads:
        f = bm.faces.new([bm.verts.new(p) for p in pts])
        f.material_index = mi
        for l in f.loops:
            w = l.vert.co
            n = f.normal
            # metres in the face's own plane: along the facade and up, or plan for flat faces
            l[uv].uv = (w.y, w.z) if abs(n.z) < 0.7 else (w.x, w.y)
    bm.normal_update()
    bm.to_mesh(o.data); bm.free()
    o.data.update()
    return len(o.data.polygons)

# ---- arcade: front wall with round-arched openings, piers, returns ----
quads = []
span = Y1 - Y0
op = (span - (BAYS + 1) * PIER) / BAYS
R = op / 2
N = 8
for side, off in (("out", F), ("in", F - T)):
    for i in range(BAYS + 1):  # piers, full height
        ya = Y0 + i * (PIER + op); yb = ya + PIER
        q = [P(ya, off, BASE), P(yb, off, BASE), P(yb, off, TOP), P(ya, off, TOP)]
        quads.append((q if side == "out" else q[::-1], 0))
    for i in range(BAYS):  # spandrels over each arch
        y0 = Y0 + PIER + i * (PIER + op); yc = y0 + R
        for k in range(N):
            a0 = math.pi * (1 - k / N); a1 = math.pi * (1 - (k + 1) / N)
            ya, za = yc + R * math.cos(a0), SPRING + R * math.sin(a0)
            yb, zb = yc + R * math.cos(a1), SPRING + R * math.sin(a1)
            q = [P(ya, off, za), P(yb, off, zb), P(yb, off, TOP), P(ya, off, TOP)]
            quads.append((q if side == "out" else q[::-1], 0))
for i in range(BAYS):  # intrados and jambs through the wall
    y0 = Y0 + PIER + i * (PIER + op); y1 = y0 + op; yc = y0 + R
    quads.append(([P(y0, F, BASE), P(y0, F, SPRING), P(y0, F - T, SPRING), P(y0, F - T, BASE)], 0))
    quads.append(([P(y1, F - T, BASE), P(y1, F - T, SPRING), P(y1, F, SPRING), P(y1, F, BASE)], 0))
    for k in range(N):
        a0 = math.pi * (1 - k / N); a1 = math.pi * (1 - (k + 1) / N)
        ya, za = yc + R * math.cos(a0), SPRING + R * math.sin(a0)
        yb, zb = yc + R * math.cos(a1), SPRING + R * math.sin(a1)
        quads.append(([P(ya, F, za), P(yb, F, zb), P(yb, F - T, zb), P(ya, F - T, za)], 0))
# wall top cap and the two returns back to the facade (south bay face at 0, north bay face at +0.75)
quads.append(([P(Y0, F - T, TOP), P(Y1, F - T, TOP), P(Y1, F, TOP), P(Y0, F, TOP)], 0))
quads.append(([P(Y0, 0.02, BASE), P(Y0, F, BASE), P(Y0, F, TOP), P(Y0, 0.02, TOP)], 0))
quads.append(([P(Y1, F, BASE), P(Y1, 0.77, BASE), P(Y1, 0.77, TOP), P(Y1, F, TOP)], 0))
arc = obj("CM_Partridge_E_arcade_UNVERIFIED", ["wall"])
n_arc = build(arc, quads)

# ---- shed roof: tiles on top, soffit under, fascia at the eave and the two ends ----
EAVE = F + 0.45
quads = []
quads.append(([P(Y0, EAVE, roof_z(EAVE)), P(Y1, EAVE, roof_z(EAVE)), P(Y1, OFF_W, roof_z(OFF_W)), P(Y0, OFF_W, roof_z(OFF_W))], 0))
quads.append(([P(Y0, OFF_W, roof_z(OFF_W) - 0.14), P(Y1, OFF_W, roof_z(OFF_W) - 0.14), P(Y1, EAVE, roof_z(EAVE) - 0.14), P(Y0, EAVE, roof_z(EAVE) - 0.14)], 1))
quads.append(([P(Y0, EAVE, roof_z(EAVE) - 0.14), P(Y1, EAVE, roof_z(EAVE) - 0.14), P(Y1, EAVE, roof_z(EAVE)), P(Y0, EAVE, roof_z(EAVE))], 2))
for y, s in ((Y0, 0.02), (Y1, 0.77)):
    q = [P(y, s, roof_z(s) - 0.14), P(y, EAVE, roof_z(EAVE) - 0.14), P(y, EAVE, roof_z(EAVE)), P(y, s, roof_z(s))]
    quads.append((q if y == Y0 else q[::-1], 2))
roof = obj("CM_Partridge_E_arcade_shed_roof_UNVERIFIED", ["tile", "soffit", "fascia"])
n_roof = build(roof, quads)

# ---- tall round-arched window on the centre pier (y 254.5 to 257.1 between the window columns) ----
YC, W2 = 255.8, 1.0            # centre and half width
OFFP = -0.75 + 0.03            # the pier face (-0.75) and a little proud of it
SILL, SPR = 148.1, 151.3
quads = []
# glass: the rectangle and the half round as quads
quads.append(([P(YC - W2, OFFP, SILL), P(YC + W2, OFFP, SILL), P(YC + W2, OFFP, SPR), P(YC - W2, OFFP, SPR)], 0))
for k in range(N):
    a0, a1 = math.pi * k / N, math.pi * (k + 1) / N
    quads.append(([P(YC, OFFP, SPR), P(YC + W2 * math.cos(a0), OFFP, SPR + W2 * math.sin(a0)), P(YC + W2 * math.cos(a1), OFFP, SPR + W2 * math.sin(a1))], 0))
# frame: a 0.12 m band round the opening, 0.05 m proud of the glass
FO, FW = OFFP + 0.05, 0.12
quads.append(([P(YC - W2 - FW, FO, SILL - FW), P(YC + W2 + FW, FO, SILL - FW), P(YC + W2 + FW, FO, SILL), P(YC - W2 - FW, FO, SILL)], 1))
for s in (-1, 1):
    y0, y1 = sorted((YC + s * W2, YC + s * (W2 + FW)))
    quads.append(([P(y0, FO, SILL), P(y1, FO, SILL), P(y1, FO, SPR), P(y0, FO, SPR)], 1))
for k in range(N):
    a0, a1 = math.pi * k / N, math.pi * (k + 1) / N
    i0 = P(YC + W2 * math.cos(a0), FO, SPR + W2 * math.sin(a0)); i1 = P(YC + W2 * math.cos(a1), FO, SPR + W2 * math.sin(a1))
    o0 = P(YC + (W2 + FW) * math.cos(a0), FO, SPR + (W2 + FW) * math.sin(a0)); o1 = P(YC + (W2 + FW) * math.cos(a1), FO, SPR + (W2 + FW) * math.sin(a1))
    quads.append(([i0, o0, o1, i1], 1))
# one mullion and the transom at the spring line
quads.append(([P(YC - 0.04, FO, SILL), P(YC + 0.04, FO, SILL), P(YC + 0.04, FO, SPR + W2), P(YC - 0.04, FO, SPR + W2)], 1))
quads.append(([P(YC - W2, FO, SPR - 0.04), P(YC + W2, FO, SPR - 0.04), P(YC + W2, FO, SPR + 0.04), P(YC - W2, FO, SPR + 0.04)], 1))
win = obj("CM_Partridge_E_centre_arched_window_UNVERIFIED", ["glass", "frame"])
n_win = build(win, quads)
# ---- the north entrance was an open hole through to the lawn behind: glass doors in a bronze frame ----
for n in ("TX_Partridge_dark_ribbon_glass_UNVERIFIED", "TX_Partridge_bronze_mullion_UNVERIFIED"):
    if n not in bpy.data.materials:
        raise SystemExit(f"{TAG} ERROR missing material {n}")
MATS["dglass"] = "TX_Partridge_dark_ribbon_glass_UNVERIFIED"; MATS["bronze"] = "TX_Partridge_bronze_mullion_UNVERIFIED"
DY0, DY1, DOFF, DZ0, DZ1 = 261.45, 263.95, 1.68, 139.0, 142.9
quads = [([P(DY0, DOFF, DZ0), P(DY1, DOFF, DZ0), P(DY1, DOFF, DZ1), P(DY0, DOFF, DZ1)], 0)]
FB = DOFF + 0.04
for y0, y1, z0, z1 in ((DY0, DY0 + 0.08, DZ0, DZ1), (DY1 - 0.08, DY1, DZ0, DZ1), ((DY0 + DY1) / 2 - 0.05, (DY0 + DY1) / 2 + 0.05, DZ0, DZ1), (DY0, DY1, DZ1 - 0.1, DZ1), (DY0, DY1, 140.2, 140.3)):
    quads.append(([P(y0, FB, z0), P(y1, FB, z0), P(y1, FB, z1), P(y0, FB, z1)], 1))
door = obj("CM_Partridge_E_north_entrance_doors_UNVERIFIED", ["dglass", "bronze"])
n_door = build(door, quads)
print(TAG, "north entrance doors faces", n_door)
print(TAG, "arcade bays", BAYS, "opening", round(op, 2), "faces", n_arc, "roof", n_roof, "window", n_win, "top", round(TOP, 2))
