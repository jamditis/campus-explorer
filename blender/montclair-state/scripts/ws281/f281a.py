# ws281 f281a (merge208 CHAIN, base meshes): Life Hall's one-storey wing north-east of CCOM's east bay at its LiDAR roof, with
# the yellow rail on it (Joe's phone shots from the east lounge, Nov 28: the railed platform stands on a low roof left of the
# window, facing south-east). In the CCOM building frame (u = x cos 13.66 - y sin 13.66, v = x sin 13.66 + y cos 13.66) the
# 2017 3DEP returns show a flat roof at 141.30 (median of 268 returns, p10..p90 141.29..141.34) over u 30.0..35.0,
# v 13.0..34.2; west of it Life Hall's roofs stand at 144.4..145.1, north of it 144.8, south of it CCOM (the scripted shell).
# The main model runs Life Hall's roof (147.7) and walls over the whole wing.
# - Every rendered Life Hall object (and the shared gutters, downspouts and streak decals) is bisected on the wing's planes
#   (u 30.0, v 13.0, v 34.2, z 141.30) and its faces inside u 30.0..36.2 (the eave overhang included), v 13.0..34.2 above 141.30 go: roof, the east wall's
#   upper storeys, eaves, gutters; the window reveals and sills of the upper row go whole (above 139.5). Nothing outside
#   that prism moves (checked). The Blender renders still draw the main model's shader windows on the wall up to the roof;
#   the tiles carry no shader windows.
# - Where the taller block now ends (u 30.0, v 34.2), its clay roof comes down in a hip to an eave at 145.35 within 5 m of the
#   edge (Life Hall's own pitch), its cut edges get walls down to 141.30 in Life Hall's stucco, with Life Hall's cornice
#   (soffit and fascia 0.5 m out) and a white stucco band at their foot. Windows in that wall: UNVERIFIED, none drawn (no
#   photo of it found; asked Joe).
# - The wing's roof: one membrane face at 141.30 over u 30.0..34.63 (the main model's east wall stands at u 34.57; the LiDAR
#   edge at 35.0 is its coping), v 13.0..34.2, with a 0.3 m coping on the east edge lapping the wall by 5 cm.
# - The rail: yellow pipe posts every ~1.8 m 0.15 m in from the east edge, a top rail at 1.07 m and a mid rail at 0.53 m
#   (the main model's deck rail: CCOM_rail_yellow_20261014jf). Its line and post pitch are UNVERIFIED.
# - The main model's misplaced railed deck in front of the bay (CCOM_rb_rail_*, CCOM_raisedbox*) goes: the LiDAR is ground there.
# The hip, the step walls and their cornice and band, the low roof and the rail are objects of their own (names below).
import bpy, bmesh, math
from mathutils import Vector, kdtree
TAG = 'F281A'; OB = bpy.data.objects
A = math.radians(13.66); CA, SA = math.cos(A), math.sin(A)
U0, U1, UX, V0, V1, ZR = 30.0, 34.63, 36.2, 13.0, 34.2, 141.30
ZE, HIP, PITCH = 145.35, 5.0, 0.47  # Life Hall's eave (barrel tile course 145.33..145.60) and the depth of its hip ring
ZWIN = 139.5  # above the ground-floor row's heads (138.1), below the upper row's sills (139.76)
fr = lambda p: (p.x * CA - p.y * SA, p.x * SA + p.y * CA)
W = lambda u, v, z: Vector((u * CA + v * SA, -u * SA + v * CA, z))
EPS = 0.005
def inside(p, e=0.0):
    u, v = fr(p); return U0 - e <= u <= UX + e and V0 - e <= v <= V1 + e
# Life Hall, the gutters, downspouts and streak decals it shares with CCOM, and the main model's own CCOM eave pieces that
# ran on under Life Hall's taller roof (barrel tile course, fascia, coping strips at 143.1..143.5): the tiles take the main
# model's CCOM out only within the ccom volumes, which end at v 13.7 here.
NAMES = ('Life Hall', 'Gutters half-round (3f, Life/CCOM', 'Downspouts (3f)', 'Eave drip / moss streaks on stucco (3g)',
         'School of Communication and Media', 'el coping strips School of Communication and Media', 'CCOM_east_')
w = OB['Life Hall walls']
eu = sorted(round(fr(w.matrix_world @ p.center)[0], 2) for p in w.data.polygons
            if abs((w.matrix_world.to_3x3() @ p.normal).z) < 0.2 and 33 < fr(w.matrix_world @ p.center)[0] < 37
            and V0 < fr(w.matrix_world @ p.center)[1] < V1)
print(TAG, 'Life Hall east wall faces at u', eu[:12], flush=True)
targets = [o for o in OB if o.type == 'MESH' and not o.hide_render and o.name.startswith(NAMES)]
roof_obj = OB['Life Hall roof (LiDAR)']
HIPPED = ('Life Hall roof (LiDAR)', 'Life Hall hip + ridge cap tiles', 'Life Hall barrel tile eave course',
          'Life Hall eave soffit + fascia + rafter tails', 'Gutters half-round (3f, Life/CCOM')
def edge_dist(p):  # metres from the taller block's new eave lines (u U0 along the wing, v V1 along it), outside the wing
    u, v = fr(p)
    if v < V0 - 0.01 or (U0 + 0.01 < u and v < V1 - 0.01): return 1e9  # the cut lines themselves are on the eave (d = 0)
    dw = math.hypot(max(0.0, U0 - u), max(0.0, v - V1)) if u <= U0 + 0.01 else 1e9
    # the north block reaches past the wing's east wall (to u ~39); its new south eave runs to the cut's east end (UX)
    dn = math.hypot(max(0.0, U0 - u), max(0.0, v - V1)) if v >= V1 - 0.01 and u <= UX + 0.01 else 1e9
    return min(dw, dn)
edges_out = []  # cut roof edges on the step lines, world coordinates
for o in targets:
    mw = o.matrix_world; me = o.data
    if me.users > 1:
        o.data = me.copy(); me = o.data
    # the wing's upper window row (reveals and sills of the storey above its roof, 139.76..142.47) goes whole: cut at the
    # roof it read as windows sliced by the coping
    zcut = ZWIN if o.name == 'Life Hall window reveals + sills' else ZR
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(mw)
    hipped = o.name.startswith(HIPPED)
    before = [v.co.copy().freeze() for v in bm.verts if not (inside(v.co, EPS) and v.co.z > zcut - EPS)
              and not (hipped and edge_dist(v.co) < HIP and v.co.z > ZE + PITCH * edge_dist(v.co))]
    planes = [(W(U0, 0, 0), W(1, 0, 0) - W(0, 0, 0)), (W(0, V0, 0), W(0, 1, 0) - W(0, 0, 0)), (W(0, V1, 0), W(0, 1, 0) - W(0, 0, 0)),
              (W(UX, 0, 0), W(1, 0, 0) - W(0, 0, 0)), (Vector((0, 0, zcut)), Vector((0, 0, 1)))]
    for co, no in planes:
        fs = [f for f in bm.faces if any(inside(v.co, 0.5) for v in f.verts) and max(v.co.z for v in f.verts) > zcut]
        if not fs: break
        bmesh.ops.bisect_plane(bm, geom=fs + list({e for f in fs for e in f.edges}) + list({v for f in fs for v in f.verts}),
                               plane_co=co, plane_no=no, dist=0.0005)
    gone = [f for f in bm.faces if all(inside(v.co, EPS) and v.co.z > zcut - EPS for v in f.verts)
            and inside(f.calc_center_median()) and f.calc_center_median().z > zcut + 0.01]
    bmesh.ops.delete(bm, geom=gone, context='FACES')
    # the taller block's roof comes down to an eave on its new edges: a hip rising from ZE at the edge at Life Hall's own
    # pitch ((147.7 - 145.35) / 5 m), so no tile ring stands cut off above the low roof
    if hipped:
        # long roof faces cross the hip zone: split them every 0.5 m first, so the hip is a slope and not spikes
        for k in range(1, int(HIP / 0.5) + 1):
            for co, no in ((W(U0 - 0.5 * k, 0, 0), W(1, 0, 0) - W(0, 0, 0)), (W(0, V1 + 0.5 * k, 0), W(0, 1, 0) - W(0, 0, 0))):
                fs = [f for f in bm.faces if any(edge_dist(v.co) < HIP + 0.5 for v in f.verts)]
                if fs:
                    bmesh.ops.bisect_plane(bm, geom=fs + list({e for f in fs for e in f.edges}) + list({v for f in fs for v in f.verts}),
                                           plane_co=co, plane_no=no, dist=0.0005)
        for v in bm.verts:
            d = edge_dist(v.co)
            if d < HIP and v.co.z > ZE + PITCH * d: v.co.z = ZE + PITCH * d
        if o == roof_obj:  # the hip faces (moved to the UNVERIFIED object below)
            names = [m.name if m else '' for m in me.materials]
            if 'Roof_tile_or_membrane' not in names: me.materials.append(bpy.data.materials['Roof_tile_or_membrane']); names.append('Roof_tile_or_membrane')
            ti = names.index('Roof_tile_or_membrane'); hipf = []
            for f in bm.faces:
                if f.normal.z > 0.3 and all(edge_dist(v.co) < HIP + 0.01 for v in f.verts) and max(v.co.z for v in f.verts) > ZR + 0.5:
                    f.material_index = ti; hipf.append(f)
            nh = len(hipf)
            print(TAG, 'hip faces in clay tile', nh, flush=True)
    if o == roof_obj:
        # the hip is inferred: its faces move to the UNVERIFIED object below (world coordinates, material names)
        hip_faces = [([v.co.copy() for v in f.verts], 'Roof_tile_or_membrane') for f in hipf]
        for e in bm.edges:
            if len(e.link_faces) != 1: continue
            a, b = e.verts[0].co, e.verts[1].co
            if min(a.z, b.z) <= ZR + 0.01: continue
            (ua, va), (ub, vb) = fr(a), fr(b)
            on_w = abs(ua - U0) < 0.01 and abs(ub - U0) < 0.01 and V0 - EPS <= min(va, vb) and max(va, vb) <= V1 + EPS
            on_n = abs(va - V1) < 0.01 and abs(vb - V1) < 0.01 and U0 - EPS <= min(ua, ub) and max(ua, ub) <= UX + EPS
            if on_w or on_n: edges_out.append((a.copy(), b.copy(), 'w' if on_w else 'n'))
    if o == roof_obj:
        bmesh.ops.delete(bm, geom=hipf, context='FACES_ONLY')
    after = [v.co.copy().freeze() for v in bm.verts]
    kd = kdtree.KDTree(len(after))
    for i, c in enumerate(after): kd.insert(c, i)
    kd.balance()
    miss = [c for c in before if kd.find(c)[2] > 0.001]
    print(TAG, o.name[:50], 'faces removed', len(gone), 'outside verts kept', not miss, flush=True)
    if miss: raise SystemExit(TAG + ' refused: vertices outside the wing moved in ' + o.name)
    bm.transform(mw.inverted()); bm.to_mesh(me); bm.free(); me.update()
# Campus-wide roof pieces on the part of Life Hall's flat roof the wing and the hip took (Roof_parapet, Roof_coping, Roof_pent,
# Roof_hvac; UNVERIFIED like the rest): inside RING (the wing, the hip zone and 1.5 m more) above 145.4 they go, cut at the ring.
# They export in context.glb and t_-1_0, which this session does not re-export: blender/scripted/ccomeast's supersede
# volume takes the same faces out of the published tiles (same ring, same level).
RING = [(U0 - 6.5, V0), (UX, V0), (UX, V1), (U1, V1), (U1, V1 + 6.5), (U0 - 6.5, V1 + 6.5)]  # the wing and its hip zone
def in_ring(p):
    u, v = fr(p); c = False
    for i in range(len(RING)):
        (ua, va), (ub, vb) = RING[i], RING[i - 1]
        if (va > v) != (vb > v) and u < (ub - ua) * (v - va) / (vb - va) + ua: c = not c
    return c
for name in ('Roof_parapet', 'Roof_coping', 'Roof_pent', 'Roof_hvac'):
    o = OB.get(name)
    if o is None: continue
    mw = o.matrix_world; bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(mw)
    lines = [(W(RING[i][0], RING[i][1], 0), W(RING[i - 1][0], RING[i - 1][1], 0)) for i in range(len(RING))]
    near = lambda f: any(in_ring(v.co) for v in f.verts) and max(v.co.z for v in f.verts) > 145.4
    for pa, pb in lines + [(None, None)]:
        fs = [f for f in bm.faces if near(f)]
        if not fs: break
        if pa is None: co, no = Vector((0, 0, 145.4)), Vector((0, 0, 1))
        else: d = (pb - pa); co, no = pa, Vector((-d.y, d.x, 0)).normalized()
        bmesh.ops.bisect_plane(bm, geom=fs + list({e for f in fs for e in f.edges}) + list({v for f in fs for v in f.verts}),
                               plane_co=co, plane_no=no, dist=0.0005)
    drop = [f for f in bm.faces if in_ring(f.calc_center_median()) and f.calc_center_median().z > 145.4]
    bmesh.ops.delete(bm, geom=drop, context='FACES')
    bm.transform(mw.inverted()); bm.to_mesh(o.data); bm.free(); o.data.update()
    print(TAG, name, 'faces removed in the hip ring', len(drop), flush=True)
print(TAG, 'step edges', {k: sum(1 for e in edges_out if e[2] == k) for k in 'wn'}, flush=True)
# Three new objects, beside the roof in its collection: the hip with the step walls, cornice and band, the low roof, and
# the rail. A one-tile export reuses the chunk plan, so run281.sh's caller adds all three names to t_0_0's list in
# web/build/main/chunks.json (a full plan puts them there by position).
def new_obj(name):
    old = OB.get(name)
    if old: bpy.data.objects.remove(old)
    m = bpy.data.meshes.new(name); o = bpy.data.objects.new(name, m)
    for c in roof_obj.users_collection: c.objects.link(o)
    return o
step = new_obj('WS281_LifeHall_hip_step_walls_cornice_UNVERIFIED')
me = step.data; mw = step.matrix_world; inv = mw.inverted()
def mat(name):
    m = bpy.data.materials.get(name)
    if m is None: raise SystemExit(TAG + ' refused: no material ' + name)
    if name not in [x.name for x in me.materials if x]: me.materials.append(m)
    return [x.name if x else '' for x in me.materials].index(name)
M_WALL = mat('Wall_stucco_mission')
bm = bmesh.new(); bm.from_mesh(me); uvl = bm.loops.layers.uv.active or bm.loops.layers.uv.new()
def face(pts, mi, want=None):
    f = bm.faces.new([bm.verts.new(inv @ p) for p in pts]); f.material_index = mi; f.normal_update()
    if want is not None and (mw.to_3x3() @ f.normal).dot(want) < 0: f.normal_flip()
    for l in f.loops:
        w = mw @ l.vert.co; u, v = fr(w); l[uvl].uv = (u + v * 0.0, w.z) if abs(f.normal.z) < 0.5 else (u, v)
    return f
east = W(1, 0, 0) - W(0, 0, 0); north = W(0, 1, 0) - W(0, 0, 0); up = Vector((0, 0, 1))
M_TILE = mat('Roof_tile_or_membrane')  # the material of Life Hall's own roof, tile ring and flat top alike
for pts, _m in hip_faces:  # the hip, as it was cut out of the roof
    face(pts, M_TILE, up)
for a, b, k in edges_out:  # step walls, facing the low roof
    face([a, b, Vector((b.x, b.y, ZR)), Vector((a.x, a.y, ZR))], M_WALL, east if k == 'w' else -north)
# Life Hall's cornice on the new eaves (soffit and fascia 0.5 m out, as its other eaves) and a white band at the wall's foot
M_FAS = mat('Eave_fascia_dark_wood'); M_BAND = mat('Stucco_band_white')
OUT, ZS, BH = 0.5, ZE - 0.5, 0.25
face([W(U0, V0, ZS), W(U0 + OUT, V0, ZS), W(U0 + OUT, V1 - OUT, ZS), W(U0, V1, ZS)], M_FAS, -up)
face([W(U0 + OUT, V0, ZS), W(U0 + OUT, V1 - OUT, ZS), W(U0 + OUT, V1 - OUT, ZE), W(U0 + OUT, V0, ZE)], M_FAS, east)
face([W(U0, V1, ZS), W(U0 + OUT, V1 - OUT, ZS), W(U1, V1 - OUT, ZS), W(U1, V1, ZS)], M_FAS, -up)
face([W(U0 + OUT, V1 - OUT, ZS), W(U1, V1 - OUT, ZS), W(U1, V1 - OUT, ZE), W(U0 + OUT, V1 - OUT, ZE)], M_FAS, -north)
face([W(U0 + 0.05, V0, ZR), W(U0 + 0.05, V1 - 0.05, ZR), W(U0 + 0.05, V1 - 0.05, ZR + BH), W(U0 + 0.05, V0, ZR + BH)], M_BAND, east)
face([W(U0, V0, ZR + BH), W(U0 + 0.05, V0, ZR + BH), W(U0 + 0.05, V1 - 0.05, ZR + BH), W(U0, V1, ZR + BH)], M_BAND, up)
face([W(U0 + 0.05, V1 - 0.05, ZR), W(U1, V1 - 0.05, ZR), W(U1, V1 - 0.05, ZR + BH), W(U0 + 0.05, V1 - 0.05, ZR + BH)], M_BAND, -north)
face([W(U0, V1, ZR + BH), W(U1, V1, ZR + BH), W(U1, V1 - 0.05, ZR + BH), W(U0 + 0.05, V1 - 0.05, ZR + BH)], M_BAND, up)
bm.to_mesh(me); bm.free(); me.update()
def begin(name):
    global me, mw, inv, bm, uvl
    o = new_obj(name); me = o.data; mw = o.matrix_world; inv = mw.inverted()
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new()
    return o
low = begin('WS281_LifeHall_low_roof_141.30_LiDAR')
mem = bpy.data.materials.get('WS281_LifeHall_low_roof_membrane_UNVERIFIED')
if mem is None:
    mem = bpy.data.materials['PO_Feliciano_membrane_seamed_UNVERIFIED'].copy(); mem.name = 'WS281_LifeHall_low_roof_membrane_UNVERIFIED'
M_ROOF = mat(mem.name); M_CAP = mat('ek_coping_metal')
face([W(U0, V0, ZR), W(U1, V0, ZR), W(U1, V1, ZR), W(U0, V1, ZR)], M_ROOF, up)
CAP = 0.3; ZC = ZR + 0.25  # coping on the east edge: top, outer and inner faces
face([W(U1 - CAP, V0, ZC), W(U1, V0, ZC), W(U1, V1, ZC), W(U1 - CAP, V1, ZC)], M_CAP, up)
face([W(U1, V0, ZR - 0.1), W(U1, V1, ZR - 0.1), W(U1, V1, ZC), W(U1, V0, ZC)], M_CAP, east)
face([W(U1 - CAP, V0, ZR), W(U1 - CAP, V1, ZR), W(U1 - CAP, V1, ZC), W(U1 - CAP, V0, ZC)], M_CAP, -east)
def bar(p, q, s):  # a square bar from p to q, side s
    d = (q - p).normalized(); a = d.cross(up if abs(d.z) < 0.9 else east).normalized() * (s / 2); b = d.cross(a).normalized() * (s / 2)
    c = [p + a + b, p - a + b, p - a - b, p + a - b]; e = [x + (q - p) for x in c]
    for i in range(4):
        face([c[i], c[(i + 1) % 4], e[(i + 1) % 4], e[i]], M_RAIL, (c[i] + c[(i + 1) % 4]) / 2 - p)
    face(c[::-1], M_RAIL, -d); face(e, M_RAIL, d)
bm.to_mesh(me); bm.free(); me.update()
rail = begin('WS281_LifeHall_low_roof_rail_yellow_UNVERIFIED'); M_RAIL = mat('CCOM_rail_yellow_20261014jf')
UR = U1 - 0.15; n = max(2, round((V1 - V0 - 0.4) / 1.8)); vs = [V0 + 0.2 + i * (V1 - V0 - 0.4) / n for i in range(n + 1)]
for v in vs: bar(W(UR, v, ZC), W(UR, v, ZR + 1.07), 0.05)
for h in (1.07, 0.53): bar(W(UR, vs[0], ZR + h), W(UR, vs[-1], ZR + h), 0.045)
bm.to_mesh(me); bm.free(); me.update()
print(TAG, 'roof, coping, rail added: posts', len(vs), flush=True)
# the misplaced deck
deck = [o for o in OB if o.name.startswith(('CCOM_rb_rail_', 'CCOM_raisedbox'))]
for o in deck: bpy.data.objects.remove(o)
print(TAG, 'deck objects removed', len(deck), flush=True)
