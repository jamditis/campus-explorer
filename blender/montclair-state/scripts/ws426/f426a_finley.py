# sbx-cemid: Finley Hall reads as a building with windows, not a blank stucco box.
#
# Before: "Finley Hall walls" was 90 plain stucco strips (one per 1.45 m bay, normals facing in) with no openings,
# and "Finley Hall roof (LiDAR, ws409 level UNVERIFIED)" was a 2,224-face flat scan at 145.4 m with tile and fascia
# eave faces that stopped under the 146.2 m wall top.
# After: every bay gets two window openings (ground and upper floor) with stucco piers between, 0.15 m reveals and
# dark recessed glass (the viewer draws rooms and night light behind vertical glass). Bays next to a door keep a
# solid ground floor. The roof is one clean flat membrane at 145.4 m inside a 0.8 m parapet with a coping.
# Window layout (ribbon bands per floor) follows the P&S courtyard photo of a 1957 two-storey block; which facade
# that photo shows is not known, so the layout is UNVERIFIED. Sill and head levels are the agent's choice.
import bpy, bmesh, math
from mathutils import Vector

TAG = "FCM_FINLEY"
W = bpy.data.objects.get("Finley Hall walls")
R = bpy.data.objects.get("Finley Hall roof (LiDAR, ws409 level UNVERIFIED)")
if W is None or R is None:
    raise SystemExit(f"{TAG} ERROR missing Finley objects")
GLASS = bpy.data.materials.get("OJ_Schmitt_glass_tinted_UNVERIFIED")
if GLASS is None:
    raise SystemExit(f"{TAG} ERROR missing glass material")

mw = W.matrix_world.copy()
imw = mw.inverted()
me = W.data
uvl = me.uv_layers.active
before_faces = len(me.polygons) + len(R.data.polygons)

# ---- collect strips (world space) ----
strips = []
cx = cy = 0.0; n = 0
for v in me.vertices:
    p = mw @ v.co; cx += p.x; cy += p.y; n += 1
C = Vector((cx / n, cy / n, 0))
for p in me.polygons:
    vs = [(mw @ me.vertices[i].co, uvl.data[li].uv.copy() if uvl else None) for i, li in zip(p.vertices, p.loop_indices)]
    if len(vs) != 4:
        raise SystemExit(f"{TAG} ERROR non-quad wall face {p.index}")
    vs.sort(key=lambda t: t[0].z)
    bot, top = vs[:2], vs[2:]
    mid = sum((t[0] for t in vs), Vector()) / 4
    nrm = (mw.to_3x3() @ p.normal); nrm.z = 0; nrm.normalize()
    if nrm.dot(mid - C) < 0:
        nrm = -nrm  # face the outside
    tan = Vector((-nrm.y, nrm.x, 0))  # left to right seen from outside
    bot.sort(key=lambda t: t[0].dot(tan)); top.sort(key=lambda t: t[0].dot(tan))
    strips.append(dict(i=p.index, n=nrm, t=tan, bl=bot[0], br=bot[1], tl=top[0], tr=top[1]))

# door positions (Finley's OF_* entrance parts)
doors = []
for o in bpy.data.objects:
    if o.name.startswith("OF_") and o.type == "MESH" and any(k in o.name for k in ("frame", "leaf", "vestibule", "canopy")):
        bb = [o.matrix_world @ Vector(b) for b in o.bound_box]
        doors.append(sum(bb, Vector()) / 8)

def near_door(s):
    a, b = s["bl"][0], s["br"][0]
    for d in doors:
        ab = b - a; ab.z = 0
        u = (Vector((d.x - a.x, d.y - a.y, 0))).dot(ab) / ab.length_squared
        foot = a + ab * max(0.0, min(1.0, u))
        if (Vector((d.x, d.y, 0)) - Vector((foot.x, foot.y, 0))).length < 1.6 and -0.6 < u < 1.6:
            return True
    return False

# neighbours along the same facade: a strip whose left/right bottom corner meets another strip with the same normal
def key(p):
    return (round(p.x, 1), round(p.y, 1))
by_corner = {}
for s in strips:
    by_corner.setdefault(key(s["bl"][0]), []).append(s)
    by_corner.setdefault(key(s["br"][0]), []).append(s)
for s in strips:
    s["endL"] = not any(o is not s and o["n"].dot(s["n"]) > 0.99 for o in by_corner[key(s["bl"][0])])
    s["endR"] = not any(o is not s and o["n"].dot(s["n"]) > 0.99 for o in by_corner[key(s["br"][0])])

ffl = max(max(s["bl"][0].z, s["br"][0].z) for s in strips)
ZT = max(s["tl"][0].z for s in strips)
FLOORS = [(ffl + 0.9, ffl + 3.0), (ffl + 4.4, ffl + 6.6)]
PIER = 0.09      # half pier between bays
CORNER = 0.55    # pier at a building corner
DEPTH = 0.15     # reveal depth
print(TAG, "strips", len(strips), "doors", len(doors), "ffl", round(ffl, 2), "top", round(ZT, 2))

bm = bmesh.new()
uvb = bm.loops.layers.uv.new(uvl.name) if uvl else None

def wuv(s, u, z):
    """UV of the wall at fraction u along the strip and height z (bilinear in the original quad)."""
    if not uvl:
        return None
    zb = s["bl"][0].z + (s["br"][0].z - s["bl"][0].z) * u
    zt = s["tl"][0].z + (s["tr"][0].z - s["tl"][0].z) * u
    v = (z - zb) / max(1e-6, zt - zb)
    b = s["bl"][1].lerp(s["br"][1], u); t = s["tl"][1].lerp(s["tr"][1], u)
    return b.lerp(t, v)

def wp(s, u, z, d=0.0):
    a = s["bl"][0].lerp(s["br"][0], u)
    return Vector((a.x, a.y, z)) - s["n"] * d

def quad(pts, uvs, mat, s):
    # pts given counter-clockwise seen from where the face should face
    vs = [bm.verts.new(imw @ p) for p in pts]
    f = bm.faces.new(vs)
    f.material_index = mat
    if uvb:
        for l, uv in zip(f.loops, uvs):
            l[uvb].uv = uv if uv is not None else (0, 0)
    return f

def zb_at(s, u):
    return s["bl"][0].z + (s["br"][0].z - s["bl"][0].z) * u

n_open = 0
for s in strips:
    w = (s["br"][0] - s["bl"][0]); w.z = 0; w = w.length
    uL = (CORNER if s["endL"] else PIER) / w
    uR = 1 - (CORNER if s["endR"] else PIER) / w
    door = near_door(s)
    # horizontal bands, bottom to top: [z0, z1, solid?]
    cuts = []
    for k, (zs, zh) in enumerate(FLOORS):
        if k == 0 and door:
            continue
        cuts.append((zs, zh))
    # wall pieces: full-width bands between openings, piers beside openings
    zprev = None
    levels = []  # list of (zlow, zhigh, is_opening)
    z = None
    edges = [("base", None)] + [(c, None) for c in cuts]
    lo = "base"
    for zs, zh in cuts:
        levels.append((lo, zs, False)); levels.append((zs, zh, True)); lo = zh
    levels.append((lo, "top", False))
    for zl, zh, opening in levels:
        def zz(val, u):
            if val == "base":
                return zb_at(s, u)
            if val == "top":
                return s["tl"][0].z + (s["tr"][0].z - s["tl"][0].z) * u
            return val
        if not opening:
            pts = [wp(s, 0, zz(zl, 0)), wp(s, 1, zz(zl, 1)), wp(s, 1, zz(zh, 1)), wp(s, 0, zz(zh, 0))]
            uvs = [wuv(s, 0, pts[0].z), wuv(s, 1, pts[1].z), wuv(s, 1, pts[2].z), wuv(s, 0, pts[3].z)]
            quad(pts, uvs, 0, s)
            continue
        n_open += 1
        zs, zh = zl, zh
        for (u0, u1) in ((0, uL), (uR, 1)):  # piers
            pts = [wp(s, u0, zs), wp(s, u1, zs), wp(s, u1, zh), wp(s, u0, zh)]
            quad(pts, [wuv(s, u0, zs), wuv(s, u1, zs), wuv(s, u1, zh), wuv(s, u0, zh)], 0, s)
        # reveals (face into the opening)
        A0, A1 = wp(s, uL, zs), wp(s, uR, zs); B0, B1 = wp(s, uL, zh), wp(s, uR, zh)
        a0, a1 = wp(s, uL, zs, DEPTH), wp(s, uR, zs, DEPTH); b0, b1 = wp(s, uL, zh, DEPTH), wp(s, uR, zh, DEPTH)
        quad([A0, A1, a1, a0], [wuv(s, uL, zs)] * 2 + [wuv(s, uR, zs)] * 2, 0, s)          # sill, faces up
        quad([B1, B0, b0, b1], [wuv(s, uR, zh)] * 2 + [wuv(s, uL, zh)] * 2, 0, s)          # head, faces down
        quad([a0, b0, B0, A0], [wuv(s, uL, zs), wuv(s, uL, zh), wuv(s, uL, zh), wuv(s, uL, zs)], 0, s)  # left jamb
        quad([A1, B1, b1, a1], [wuv(s, uR, zs), wuv(s, uR, zh), wuv(s, uR, zh), wuv(s, uR, zs)], 0, s)  # right jamb
        quad([a0, a1, b1, b0], [(0, 0), (1, 0), (1, 1), (0, 1)], 1, s)                    # glass
bm.normal_update()
# orient wall faces outward: every face was built counter-clockwise from the outside already
bm.to_mesh(me)
bm.free()
if me.materials.find(GLASS.name) < 0:
    me.materials.append(GLASS)
# material_index 1 must be the glass slot
gi = me.materials.find(GLASS.name)
if gi != 1:
    for p in me.polygons:
        if p.material_index == 1:
            p.material_index = gi
me.update()
W["win_top"] = 0.0  # the stucco shader drew a generic window row from this; the openings are geometry now
W["windows_modelled"] = "real openings, sbx-cemid cm_finley.py, 2026-12-19 (layout UNVERIFIED)"
print(TAG, "walls faces", len(me.polygons), "openings", n_open)

# ---- roof: one flat membrane inside a parapet with coping ----
# footprint corners: strip ends where the facade direction changes, in order around the building
corners = []
for s in strips:
    if s["endL"]:
        corners.append(s["bl"][0])
seen = []
for c in corners:
    if not any((c.xy - q.xy).length < 0.3 for q in seen):
        seen.append(c)
ang = lambda p: math.atan2(p.y - C.y, p.x - C.x)
seen.sort(key=ang)
if len(seen) != 4:
    raise SystemExit(f"{TAG} ERROR expected 4 footprint corners, got {len(seen)}")
ZR = 145.4
rm = R.data
mats = [m.name for m in rm.materials if m]
roof_mat = rm.materials.find("Roof_tile_or_membrane")
cap_mat = len(rm.materials)
rm.materials.append(W.data.materials[0])
rimw = R.matrix_world.inverted()
bm = bmesh.new()
COP = 0.3
inner = []
for i, c in enumerate(seen):
    # move each corner inward along the bisector so the coping edge stays parallel to the walls
    p, q = seen[i - 1], seen[(i + 1) % 4]
    d1 = (c - p).normalized(); d2 = (q - c).normalized()
    n1 = Vector((-d1.y, d1.x, 0)); n2 = Vector((-d2.y, d2.x, 0))
    if n1.dot(C - c) < 0:
        n1, n2 = -n1, -n2
    b = (n1 + n2).normalized()
    inner.append(c + b * (COP / max(0.3, b.dot(n1))))
outer = [Vector((c.x, c.y, ZT)) for c in seen]
innerT = [Vector((c.x, c.y, ZT)) for c in inner]
innerR = [Vector((c.x, c.y, ZR)) for c in inner]
vs = [bm.verts.new(rimw @ p) for p in innerR]
f = bm.faces.new(vs); f.material_index = roof_mat
for i in range(4):
    j = (i + 1) % 4
    f = bm.faces.new([bm.verts.new(rimw @ p) for p in (outer[i], outer[j], innerT[j], innerT[i])]); f.material_index = cap_mat
    f = bm.faces.new([bm.verts.new(rimw @ p) for p in (innerR[i], innerR[j], innerT[j], innerT[i])]); f.material_index = cap_mat
bm.normal_update()
for f in bm.faces:
    if f.normal.z < -0.5:
        f.normal_flip()
    elif abs(f.normal.z) < 0.5:
        mid = R.matrix_world @ f.calc_center_median()
        if (R.matrix_world.to_3x3() @ f.normal).dot(C - Vector((mid.x, mid.y, 0))) < 0:
            f.normal_flip()  # parapet inner faces look into the roof
uv = bm.loops.layers.uv.new("UVMap")
for f in bm.faces:
    for l in f.loops:
        w = R.matrix_world @ l.vert.co
        l[uv].uv = (w.x * 0.25, w.y * 0.25) if f.material_index == roof_mat else (w.x * 0.25 + w.y * 0.25, w.z * 0.25)
old_uvs = [u.name for u in rm.uv_layers]
bm.to_mesh(rm)
bm.free()
rm.update()
print(TAG, "roof faces", len(rm.polygons), "mats", mats, "corners", [tuple(round(x, 2) for x in c.xy) for c in seen])
print(TAG, "faces before", before_faces, "after", len(me.polygons) + len(rm.polygons))
