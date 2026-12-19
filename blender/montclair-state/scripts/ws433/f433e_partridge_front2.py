# sbx-cemid: Partridge Hall east arcade, second pass. Runs on the model that already has the first pass
# (CM_Partridge_E_* objects from cm_partridge_front.py). From the coordinator's close look at 8 m: the arches showed
# their 8 sides, the piers looked thin, and the entrance bars and frame stubs behind were cut off by the piers. This
# rebuilds the arcade with 24-segment arches and 0.9 m deep piers on a paved floor, puts one clean row of glazed doors
# and windows on a plain back wall behind it, and adds one walk from the centre bay to the plaza paving. The arcade's
# bay count, sizes and roof pitch are read from Joe's photo 20261201_113329 and fitted to the model: UNVERIFIED.
#
# The east facade line (fitted to the WS26 window columns): x = -70.22 + 0.0645 (y - 236.5). Offsets are in x from that
# line (east positive). The recessed centre runs from y 245.5 to 267.0.
import bpy, bmesh, math
from mathutils import Vector

TAG = "FCM_PARTRIDGE_FRONT2"
MATS = {
    "wall": "WS25_Partridge_stucco_cream_JoePhoto",
    "tile": "PI_Feliciano_roof_tile_forced_UNVERIFIED",
    "soffit": "WS25_Partridge_soffit_burgundy_JoePhoto",
    "fascia": "WS25_Partridge_fascia_burgundy_JoePhoto",
    "glass": "WS26_Partridge_window_glass",
    "frame": "WS25_Partridge_window_frame_white_JoePhoto",
    "dglass": "TX_Partridge_dark_ribbon_glass_UNVERIFIED",
    "bronze": "TX_Partridge_bronze_mullion_UNVERIFIED",
    "floor": "WS4_Concrete_walk_broom_nogrid",
}
V1 = ["CM_Partridge_E_arcade_UNVERIFIED", "CM_Partridge_E_arcade_shed_roof_UNVERIFIED",
      "CM_Partridge_E_centre_arched_window_UNVERIFIED", "CM_Partridge_E_north_entrance_doors_UNVERIFIED"]
CLEAR = ["TX Partridge entrances at OSM footway junctions (form",
         "TX Partridge precast frame: piers, spandrels, top band, plinth ",
         "TY Partridge E/W spandrel weathering streaks (UNVERIFIED)",
         "TY Partridge entrance steps+landings (UNVERIFIED)",
         "TY_footway_313026405_to_Partridge_UNVERIFIED",
         "TY_footway_313026406_to_Partridge_UNVERIFIED",
         "TY_footway_313026407_to_Partridge_UNVERIFIED",
         "Partridge_E_entry_door_pane_UNVERIFIED"]
def find(prefix):
    # two of the TX names are long; match the stored name by its start
    hits = [o for o in bpy.data.objects if o.name == prefix or o.name.startswith(prefix)]
    return hits[0] if len(hits) == 1 else None
miss = [n for n in MATS.values() if n not in bpy.data.materials] + [n for n in V1 + CLEAR + ["WS26_Partridge_infill_stucco_JoePhoto"] if find(n) is None]
if miss:
    raise SystemExit(f"{TAG} ERROR missing {miss}")
for n in ("CM_Partridge_E_arcade_v2_UNVERIFIED",):
    if n in bpy.data.objects:
        raise SystemExit(f"{TAG} ERROR {n} exists already")

def xl(y):
    return -70.22 + 0.0645 * (y - 236.5)
def P(y, off, z):
    return Vector((xl(y) + off, y, z))
def off_of(v):
    return v.x - xl(v.y)

Y0, Y1 = 245.5, 267.0
COLL = find("WS26_Partridge_infill_stucco_JoePhoto").users_collection[0]

# ---- 1. take out the first pass ----
for n in V1:
    o = bpy.data.objects[n]; me = o.data
    bpy.data.objects.remove(o)
    if me.users == 0:
        bpy.data.meshes.remove(me)

# ---- 2. clear the space between the new back wall and the arcade ----
BACK = -0.9                     # the back wall's face
OFF_W = -0.95                   # shed roof meets the building here
def roof_z(off):
    return 144.8 - (off - OFF_W) * 0.21
SOFFIT_AT_WALL = roof_z(BACK) - 0.14
cleared = {}
# Every original Partridge part standing in front of the back wall under the shed roof goes: bars, frame stubs,
# landings, and the lower part of the centre pier face (cut at the soffit, so the pier above the roof stays whole).
SOFF = SOFFIT_AT_WALL
ZONE_OUT = 3.25                 # the new floor's front edge (F + 0.6): nothing beyond it is touched
def in_zone(vs):
    return (all(Y0 + 0.02 <= v.y <= Y1 - 0.02 and off_of(v) <= ZONE_OUT for v in vs)
            and any(off_of(v) > BACK + 0.02 for v in vs))
parts = {find(n) for n in CLEAR}
for o in bpy.data.objects:
    if o.type == "MESH" and not o.hide_render and "Partridge" in o.name and not o.name.startswith("CM_"):
        lo = o.matrix_world @ Vector(o.bound_box[0]); hi = o.matrix_world @ Vector(o.bound_box[6])
        if lo.z < SOFF and hi.y > Y0 and lo.y < Y1 and hi.x > xl(Y0) + BACK - 0.5 and lo.x < xl(Y1) + 3.0:
            parts.add(o)
for ob in sorted(parts, key=lambda o: o.name):
    if ob.data.users > 1:
        raise SystemExit(f"{TAG} ERROR shared mesh on {ob.name}")
    mw = ob.matrix_world; inv = mw.inverted()
    bm = bmesh.new(); bm.from_mesh(ob.data)
    cut = [f for f in bm.faces if in_zone([mw @ v.co for v in f.verts])
           and min((mw @ v.co).z for v in f.verts) < SOFF - 0.01 < max((mw @ v.co).z for v in f.verts)]
    if cut:
        geom = list({e for f in cut for e in f.edges}) + list({v for f in cut for v in f.verts}) + cut
        pco = inv @ Vector((0, 0, SOFF)); pno = (inv.to_3x3().transposed() @ Vector((0, 0, 1))).normalized()
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=pco, plane_no=pno)
    kill = [f for f in bm.faces if in_zone([mw @ v.co for v in f.verts])
            and max((mw @ v.co).z for v in f.verts) <= SOFF + 0.02]
    if kill or cut:
        bmesh.ops.delete(bm, geom=kill, context="FACES")
        bm.to_mesh(ob.data); ob.data.update()
        cleared[ob.name[:28]] = (len(cut), len(kill))
    bm.free()

def obj(name, mats):
    me = bpy.data.meshes.new(name)
    o = bpy.data.objects.new(name, me)
    COLL.objects.link(o)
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
            l[uv].uv = (w.y, w.z) if abs(f.normal.z) < 0.7 else (w.x, w.y)
    bm.normal_update(); bm.to_mesh(o.data); bm.free(); o.data.update()
    return len(o.data.polygons)

# ---- 3. floor level: just above the highest ground under the arcade ----
dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
def ground(x, y):
    o = Vector((x, y, 141.0))
    for _ in range(12):
        h, loc, nrm, i, ob, m = sc.ray_cast(dg, o, Vector((0, 0, -1)))
        if not h:
            return None
        if "Partridge" in ob.name or any(k in ob.name for k in ("Tree", "Leaf", "tree", "Lamp", "lamp", "grass", "Bench")):
            o = loc - Vector((0, 0, 0.02)); continue
        return loc.z
    return None
gz = [ground(*P(Y0 + 0.5 * k, o, 0).xy) for k in range(int((Y1 - Y0) / 0.5) + 1) for o in (0.3, 1.0, 2.0, 3.0)]
gz = [z for z in gz if z is not None]
FLOOR = max(gz) + 0.03

# ---- 4. arcade: deep piers, 24-segment round arches ----
F, T = 2.65, 0.9                # front face offset and pier depth (inner face at +1.75)
BAYS, PIER = 7, 0.75
N = 24
BASE = FLOOR - 0.3
SPRING = FLOOR + 2.1
TOP = roof_z(F) - 0.12
span = Y1 - Y0
op = (span - (BAYS + 1) * PIER) / BAYS
R = op / 2
if SPRING + R > TOP - 0.25:
    raise SystemExit(f"{TAG} ERROR arch crown {SPRING + R:.2f} too close to the wall top {TOP:.2f}")
def arch_pt(yc, k):
    a = math.pi * (1 - k / N)
    return yc + R * math.cos(a), SPRING + R * math.sin(a)
quads = []
for side, off in (("out", F), ("in", F - T)):
    for i in range(BAYS + 1):
        ya = Y0 + i * (PIER + op); yb = ya + PIER
        q = [P(ya, off, BASE), P(yb, off, BASE), P(yb, off, TOP), P(ya, off, TOP)]
        quads.append((q if side == "out" else q[::-1], 0))
    for i in range(BAYS):
        yc = Y0 + PIER + i * (PIER + op) + R
        for k in range(N):
            (ya, za), (yb, zb) = arch_pt(yc, k), arch_pt(yc, k + 1)
            q = [P(ya, off, za), P(yb, off, zb), P(yb, off, TOP), P(ya, off, TOP)]
            quads.append((q if side == "out" else q[::-1], 0))
for i in range(BAYS):
    y0 = Y0 + PIER + i * (PIER + op); y1 = y0 + op; yc = y0 + R
    quads.append(([P(y0, F, BASE), P(y0, F, SPRING), P(y0, F - T, SPRING), P(y0, F - T, BASE)], 0))
    quads.append(([P(y1, F - T, BASE), P(y1, F - T, SPRING), P(y1, F, SPRING), P(y1, F, BASE)], 0))
    for k in range(N):
        (ya, za), (yb, zb) = arch_pt(yc, k), arch_pt(yc, k + 1)
        quads.append(([P(ya, F, za), P(yb, F, zb), P(yb, F - T, zb), P(ya, F - T, za)], 0))
quads.append(([P(Y0, F - T, TOP), P(Y1, F - T, TOP), P(Y1, F, TOP), P(Y0, F, TOP)], 0))
quads.append(([P(Y0, 0.02, BASE), P(Y0, F, BASE), P(Y0, F, TOP), P(Y0, 0.02, TOP)], 0))
quads.append(([P(Y1, F, BASE), P(Y1, 0.77, BASE), P(Y1, 0.77, TOP), P(Y1, F, TOP)], 0))
arc = obj("CM_Partridge_E_arcade_v2_UNVERIFIED", ["wall"])
n_arc = build(arc, quads)

# ---- 5. shed roof ----
EAVE = F + 0.45
quads = []
quads.append(([P(Y0, EAVE, roof_z(EAVE)), P(Y1, EAVE, roof_z(EAVE)), P(Y1, OFF_W, roof_z(OFF_W)), P(Y0, OFF_W, roof_z(OFF_W))], 0))
quads.append(([P(Y0, OFF_W, roof_z(OFF_W) - 0.14), P(Y1, OFF_W, roof_z(OFF_W) - 0.14), P(Y1, EAVE, roof_z(EAVE) - 0.14), P(Y0, EAVE, roof_z(EAVE) - 0.14)], 1))
quads.append(([P(Y0, EAVE, roof_z(EAVE) - 0.14), P(Y1, EAVE, roof_z(EAVE) - 0.14), P(Y1, EAVE, roof_z(EAVE)), P(Y0, EAVE, roof_z(EAVE))], 2))
for y, s in ((Y0, 0.02), (Y1, 0.77)):
    q = [P(y, s, roof_z(s) - 0.14), P(y, EAVE, roof_z(EAVE) - 0.14), P(y, EAVE, roof_z(EAVE)), P(y, s, roof_z(s))]
    quads.append((q if y == Y0 else q[::-1], 2))
roof = obj("CM_Partridge_E_arcade_shed_roof_v2_UNVERIFIED", ["tile", "soffit", "fascia"])
n_roof = build(roof, quads)

# ---- 6. back wall with one row of doors and windows, one unit centred in each bay ----
DOOR_BAYS = {1, 3, 5}
UW = op - 0.5                   # unit width
UH = 2.7                        # unit height above the floor (door and transom)
SILL = 0.75                     # window bays: stucco below this
FR = 0.07                       # bronze frame width
GL = BACK - 0.06                # glass set back in the wall
wall_q, unit_q = [], []
zb, zt = FLOOR - 0.05, SOFFIT_AT_WALL
edges = [Y0]
for i in range(BAYS):
    yc = Y0 + PIER + i * (PIER + op) + R
    edges += [yc - UW / 2, yc + UW / 2]
edges.append(Y1)
for j in range(0, len(edges), 2):      # full-height wall between units
    ya, yb = edges[j], edges[j + 1]
    wall_q.append(([P(ya, BACK, zb), P(yb, BACK, zb), P(yb, BACK, zt), P(ya, BACK, zt)], 0))
for i in range(BAYS):
    yc = Y0 + PIER + i * (PIER + op) + R
    ya, yb = yc - UW / 2, yc + UW / 2
    z0 = FLOOR if i in DOOR_BAYS else FLOOR + SILL
    z1 = FLOOR + UH
    wall_q.append(([P(ya, BACK, z1), P(yb, BACK, z1), P(yb, BACK, zt), P(ya, BACK, zt)], 0))      # over the unit
    if z0 > zb:
        wall_q.append(([P(ya, BACK, zb), P(yb, BACK, zb), P(yb, BACK, z0), P(ya, BACK, z0)], 0))  # under a window
    # reveals back to the glass
    wall_q.append(([P(ya, GL, z0), P(ya, BACK, z0), P(ya, BACK, z1), P(ya, GL, z1)], 0))
    wall_q.append(([P(yb, BACK, z0), P(yb, GL, z0), P(yb, GL, z1), P(yb, BACK, z1)], 0))
    wall_q.append(([P(ya, BACK, z1), P(yb, BACK, z1), P(yb, GL, z1), P(ya, GL, z1)], 0))
    wall_q.append(([P(ya, GL, z0), P(yb, GL, z0), P(yb, BACK, z0), P(ya, BACK, z0)], 0))
    unit_q.append(([P(ya, GL, z0), P(yb, GL, z0), P(yb, GL, z1), P(ya, GL, z1)], 0))
    fo = GL + 0.02
    bars = [(ya, ya + FR, z0, z1), (yb - FR, yb, z0, z1), (ya, yb, z1 - FR, z1), (ya, yb, z0, z0 + FR),
            (ya, yb, FLOOR + 2.15, FLOOR + 2.15 + FR)]                                   # frame and transom
    bars.append((yc - FR / 2, yc + FR / 2, z0, FLOOR + 2.15))                             # centre mullion / door meet
    if i in DOOR_BAYS:
        bars += [(ya + 0.25, ya + 0.25 + FR, FLOOR + 1.0, FLOOR + 1.05), (yb - 0.25 - FR, yb - 0.25, FLOOR + 1.0, FLOOR + 1.05)]
    for (p0, p1, q0, q1) in bars:
        unit_q.append(([P(p0, fo, q0), P(p1, fo, q0), P(p1, fo, q1), P(p0, fo, q1)], 1))
bw = obj("CM_Partridge_E_arcade_back_wall_UNVERIFIED", ["wall"])
n_bw = build(bw, wall_q)
units = obj("CM_Partridge_E_arcade_doors_windows_UNVERIFIED", ["dglass", "bronze"])
n_units = build(units, unit_q)

# ---- 7. the tall round-arched window over the centre, with a smooth head ----
YC, W2 = 255.8, 1.0
OFFP = -0.75 + 0.03
WS, WSP = 148.1, 151.3
quads = []
quads.append(([P(YC - W2, OFFP, WS), P(YC + W2, OFFP, WS), P(YC + W2, OFFP, WSP), P(YC - W2, OFFP, WSP)], 0))
for k in range(N):
    a0, a1 = math.pi * k / N, math.pi * (k + 1) / N
    quads.append(([P(YC, OFFP, WSP), P(YC + W2 * math.cos(a0), OFFP, WSP + W2 * math.sin(a0)), P(YC + W2 * math.cos(a1), OFFP, WSP + W2 * math.sin(a1))], 0))
FO, FW = OFFP + 0.05, 0.12
quads.append(([P(YC - W2 - FW, FO, WS - FW), P(YC + W2 + FW, FO, WS - FW), P(YC + W2 + FW, FO, WS), P(YC - W2 - FW, FO, WS)], 1))
for s in (-1, 1):
    y0, y1 = sorted((YC + s * W2, YC + s * (W2 + FW)))
    quads.append(([P(y0, FO, WS), P(y1, FO, WS), P(y1, FO, WSP), P(y0, FO, WSP)], 1))
for k in range(N):
    a0, a1 = math.pi * k / N, math.pi * (k + 1) / N
    i0 = P(YC + W2 * math.cos(a0), FO, WSP + W2 * math.sin(a0)); i1 = P(YC + W2 * math.cos(a1), FO, WSP + W2 * math.sin(a1))
    o0 = P(YC + (W2 + FW) * math.cos(a0), FO, WSP + (W2 + FW) * math.sin(a0)); o1 = P(YC + (W2 + FW) * math.cos(a1), FO, WSP + (W2 + FW) * math.sin(a1))
    quads.append(([i0, o0, o1, i1], 1))
quads.append(([P(YC - 0.04, FO, WS), P(YC + 0.04, FO, WS), P(YC + 0.04, FO, WSP + W2), P(YC - 0.04, FO, WSP + W2)], 1))
quads.append(([P(YC - W2, FO, WSP - 0.04), P(YC + W2, FO, WSP - 0.04), P(YC + W2, FO, WSP + 0.04), P(YC - W2, FO, WSP + 0.04)], 1))
win = obj("CM_Partridge_E_centre_arched_window_v2_UNVERIFIED", ["glass", "frame"])
n_win = build(win, quads)

# ---- 8. paved floor under the arcade and one walk from the centre bay to the plaza ----
FL_OFF0, FL_OFF1 = BACK - 0.05, F + 0.6
WC = Y0 + PIER + 3 * (PIER + op) + R
WY0, WY1, W_OFF1 = WC - 1.5, WC + 1.5, 9.0
quads = []
quads.append(([P(Y0, FL_OFF0, FLOOR), P(Y1, FL_OFF0, FLOOR), P(Y1, FL_OFF1, FLOOR), P(Y0, FL_OFF1, FLOOR)][::-1], 0))
g = [ground(*P(y, W_OFF1, 0).xy) for y in (WY0, WC, WY1)]
g = [z for z in g if z is not None]
end = max(g) + 0.03 if g else FLOOR
steps = 8; rows = []
for k in range(steps + 1):
    o = FL_OFF1 + (W_OFF1 - FL_OFF1) * k / steps
    zl = FLOOR + (end - FLOOR) * k / steps
    g = [ground(*P(y, o, 0).xy) for y in (WY0, WC, WY1)]
    g = [z for z in g if z is not None]
    rows.append((o, max([zl] + [z + 0.03 for z in g])))
for (o0, z0), (o1, z1) in zip(rows, rows[1:]):
    quads.append(([P(WY0, o0, z0), P(WY0, o1, z1), P(WY1, o1, z1), P(WY1, o0, z0)][::-1], 0))
SK = 0.6
for ya, yb in ((Y0, WY0), (WY1, Y1)):
    quads.append(([P(ya, FL_OFF1, FLOOR), P(yb, FL_OFF1, FLOOR), P(yb, FL_OFF1, FLOOR - SK), P(ya, FL_OFF1, FLOOR - SK)][::-1], 0))
for y, s in ((Y0, 1), (Y1, -1)):
    q = [P(y, FL_OFF0, FLOOR), P(y, FL_OFF1, FLOOR), P(y, FL_OFF1, FLOOR - SK), P(y, FL_OFF0, FLOOR - SK)]
    quads.append((q if s > 0 else q[::-1], 0))
for (o0, z0), (o1, z1) in zip(rows, rows[1:]):
    quads.append(([P(WY0, o0, z0), P(WY0, o1, z1), P(WY0, o1, z1 - SK), P(WY0, o0, z0 - SK)], 0))
    quads.append(([P(WY1, o0, z0), P(WY1, o1, z1), P(WY1, o1, z1 - SK), P(WY1, o0, z0 - SK)][::-1], 0))
fl = obj("CM_Partridge_E_arcade_floor_and_walk_UNVERIFIED", ["floor"])
n_fl = build(fl, quads)

print(TAG, "v1 objects removed", len(V1), "cleared", cleared)
print(TAG, "floor %.2f spring %.2f crown %.2f top %.2f bays %d opening %.2f pier %.2f x %.2f arch segments %d"
      % (FLOOR, SPRING, SPRING + R, TOP, BAYS, op, PIER, T, N))
print(TAG, "faces arcade", n_arc, "roof", n_roof, "back wall", n_bw, "doors+windows", n_units, "window", n_win,
      "floor+walk", n_fl, "walk end %.2f" % end)
