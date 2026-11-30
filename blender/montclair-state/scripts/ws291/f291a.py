# ws291 f291a (merge208 CHAIN, base meshes, after ws279's f279a with IDS=cels2 at the door's new point): step-free ground at
# CELS doors 1 and 2 (probe291a on ws290a, Nov 29: ground minus sill 137.40).
# - CELS door 1 (west face, facing 292): the walk lies 0.1..0.38 m under the sill. A concrete landing at the sill, 3.0 m
#   wide and 1.6 m deep, then a 1.8 m wide ramp straight out at 1:12 down to where it meets the LiDAR ground. Its sides go
#   down to 0.6 m under the sill, so the ground meets a curb face. Width and line UNVERIFIED (no photo of it found).
# - CELS door 2 (south face near the south-east corner, facing 203): the ground in front stands 0.27..0.45 m over the sill and
#   climbs outward at about 1:12, so no ramp straight out can meet it; 4..5 m east along the face it falls to the sill and on
#   down. A level concrete path at the sill, 2.0 m deep, from 1.5 m west of the door to where the ground along its outer edge
#   is back at the sill, cut into the rise, with a 0.2 m concrete retaining wall along its outer edge and west end whose top
#   follows the ground 0.05 m over it. Line and width UNVERIFIED. The ground over the path stays in this file (the terrain's
#   height comes from its node stack, which this chain runs without): blender/scripted/celsland holds a supersede volume
#   with the ring this script prints, which takes the terrain, the band and the walk joints over the path out of every
#   exported tile.
# Ground heights come from GROUND (probe291c.py on the evaluated file: a grid in each door's frame), not from this file's
# base meshes.
# Objects: WS291_CELS1_ramp_UNVERIFIED, WS291_CELS2_path_UNVERIFIED, WS291_CELS2_retaining_wall_UNVERIFIED.
import bpy, bmesh, math, json, os
from mathutils import Vector
TAG = 'F291A'; OB = bpy.data.objects
S = 137.40
def frame(x, y, facing):
    n = Vector((math.sin(math.radians(facing)), math.cos(math.radians(facing)), 0.0)); t = Vector((-n.y, n.x, 0.0))
    C = Vector((x, y, 0.0))
    return (lambda u, d, z: C + t * u + n * d + Vector((0, 0, z)))
GR = json.load(open(os.environ['GROUND']))
def ground(k, u, d):
    g = GR[k]; i = min(g['nu'] - 1, max(0, round((u - g['u0']) / g['du']))); j = min(g['nd'] - 1, max(0, round((d - g['d0']) / g['dd'])))
    return g['z'][i][j]
def mat(*names):
    for nm in names:
        if nm in bpy.data.materials: return bpy.data.materials[nm]
    raise KeyError(names)
CONC = mat('Paving_concrete')
WALL = next((m for m in bpy.data.materials if m.name.lower().startswith(('concrete_wall', 'retaining', 'wall_concrete'))), CONC)
print(TAG, 'materials', CONC.name, WALL.name, flush=True)
def build(name, quads, material):
    """quads: lists of 4 world points (counter-clockwise seen from outside); UVs 1 m = 1 unit."""
    me = bpy.data.meshes.new(name); bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
    for q in quads:
        f = bm.faces.new([bm.verts.new(p) for p in q])
        nz = abs(f.normal.z) > 0.7
        for l in f.loops:
            c = l.vert.co
            l[uv].uv = (c.x, c.y) if nz else ((c.x + c.y) if abs(f.normal.x) < abs(f.normal.y) else (c.y - c.x), c.z)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free(); me.materials.append(material)
    o = OB.new(name, me); bpy.context.scene.collection.objects.link(o)
    print(TAG, name, len(me.polygons), 'faces', flush=True)
    return o
def box(P, u0, u1, d0, d1, ztop, zbot):
    """A prism in a door frame P over u0..u1, d0..d1; ztop(u, d) gives the top. Top and four sides."""
    a, b, c, e = (u0, d0), (u1, d0), (u1, d1), (u0, d1)
    T = [P(u, d, ztop(u, d)) for u, d in (a, b, c, e)]; B = [P(u, d, zbot) for u, d in (a, b, c, e)]
    # the door frame's d points outward and u to its left, so a, b, c, e run clockwise from above: reverse for the top
    q = [[T[3], T[2], T[1], T[0]]]
    for i in range(4):
        j = (i + 1) % 4; q.append([B[j], B[i], T[i], T[j]])
    return q

# CELS door 1: landing and ramp
P1 = frame(77.35, 189.20, 292.0)
LD, RW, LW = 1.6, 0.9, 1.5
L = None
for k in range(5, 80):
    l = k * 0.1; g = ground('cels1', 0, LD + l)
    if g is not None and S - l / 12 <= g + 0.02: L = l; break
assert L is not None, 'CELS 1: the ramp never meets the ground'
gend = ground('cels1', 0, LD + L)
print(TAG, 'cels1 ramp length', round(L, 2), 'end', round(S - L / 12 - S, 3), 'ground', round(gend - S, 3), flush=True)
q = box(P1, -LW, LW, 0.0, LD, lambda u, d: S, S - 0.6)
q += box(P1, -RW, RW, LD, LD + L, lambda u, d: S - (d - LD) / 12, S - 0.6)
build('WS291_CELS1_ramp_UNVERIFIED', q, CONC)

# CELS door 2: path cut into the rise, retaining wall, terrain out
P2 = frame(106.86, 150.62, 203.0)
PD, UW, WT = 2.0, -1.5, 0.2
UE = None
for k in range(10, 100):
    u = k * 0.1
    gs = [ground('cels2', u, d) for d in (0.3, 1.0, 1.7, PD + 0.1)]
    if all(g is not None and g <= S + 0.03 for g in gs): UE = u; break
assert UE is not None, 'CELS 2: the ground never comes back to the sill'
print(TAG, 'cels2 path east end u', round(UE, 2), flush=True)
build('WS291_CELS2_path_UNVERIFIED', box(P2, UW, UE, 0.0, PD, lambda u, d: S, S - 0.3), CONC)
wq = []
def wall_run(pts, out):
    """Wall segments along a polyline of (u, d) points, WT thick toward `out` (a (du, dd) unit), top 0.05 over the ground
    just outside it; a segment whose ground is at or under the sill is left out."""
    for (ua, da), (ub, db) in zip(pts, pts[1:]):
        g = [ground('cels2', u + out[0] * (WT + 0.15), d + out[1] * (WT + 0.15)) for u, d in ((ua, da), (ub, db))]
        top = [max(S + 0.05, (x if x is not None else S) + 0.05) for x in g]
        if max(top) <= S + 0.08: continue
        A0, B0 = P2(ua, da, 0), P2(ub, db, 0); o = P2(out[0] * WT, out[1] * WT, 0) - P2(0, 0, 0)
        A1, B1 = A0 + o, B0 + o
        z0 = S - 0.3
        wq.append([A0 + Vector((0, 0, top[0])), B0 + Vector((0, 0, top[1])), B1 + Vector((0, 0, top[1])), A1 + Vector((0, 0, top[0]))])
        wq.append([A0 + Vector((0, 0, z0)), B0 + Vector((0, 0, z0)), B0 + Vector((0, 0, top[1])), A0 + Vector((0, 0, top[0]))])
        wq.append([B1 + Vector((0, 0, z0)), A1 + Vector((0, 0, z0)), A1 + Vector((0, 0, top[0])), B1 + Vector((0, 0, top[1]))])
        wq.append([B0 + Vector((0, 0, z0)), B1 + Vector((0, 0, z0)), B1 + Vector((0, 0, top[1])), B0 + Vector((0, 0, top[1]))])
        wq.append([A1 + Vector((0, 0, z0)), A0 + Vector((0, 0, z0)), A0 + Vector((0, 0, top[0])), A1 + Vector((0, 0, top[0]))])
n_out = max(2, round((UE - UW) / 0.5))
wall_run([(UW + (UE - UW) * i / n_out, PD) for i in range(n_out + 1)], (0.0, 1.0))
wall_run([(UW, 0.0), (UW, PD / 2), (UW, PD)], (-1.0, 0.0))
build('WS291_CELS2_retaining_wall_UNVERIFIED', wq, WALL)
# the ring the terrain leaves (and celsland/footprint.json carries): the path and its wall
ring = [P2(UW - WT, 0.0, 0), P2(UE, 0.0, 0), P2(UE, PD + WT, 0), P2(UW - WT, PD + WT, 0)]
print(TAG, 'cels2 ring', json.dumps([[round(p.x, 2), round(p.y, 2)] for p in ring]), flush=True)
