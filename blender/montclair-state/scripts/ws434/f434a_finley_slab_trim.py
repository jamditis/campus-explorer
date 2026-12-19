# CHAIN (delta on the model that has CM_Finley_N_plaza_slab_UNVERIFIED from cm_finley_walk.py): the Finley north
# plaza slab ends at the brick wall. The scripted core grounds draw a brick wall round this plaza
# (blender/scripted/core/core_grounds.json, fence cg_wall_student_center_quad_plaza: OSM 313024785 and the LiDAR
# step), and the first slab's arc ran past it over the lawn. This rebuilds the slab at the same height with its north
# edge on the wall's centre line, so the edge hides inside the 0.3 m wall and the wall's inner face meets the paving.
import bpy, bmesh, math
from mathutils import Vector

TAG = "FCM_FINLEY_WALK2"
NAME = "CM_Finley_N_plaza_slab_UNVERIFIED"
need = [NAME, "Terrain_LiDAR_DTM_1m"]
miss = [n for n in need if n not in bpy.data.objects] + [n for n in ("WS4_Concrete_walk_broom_nogrid",) if n not in bpy.data.materials]
if miss:
    raise SystemExit(TAG + " missing " + repr(miss))
old = bpy.data.objects[NAME]
ter = bpy.data.objects["Terrain_LiDAR_DTM_1m"]
dg = bpy.context.evaluated_depsgraph_get()

def ray_z(ob, x, y):
    inv = ob.matrix_world.inverted()
    ok, loc, n, i = ob.ray_cast(inv @ Vector((x, y, 400.0)), Vector((0, 0, -1)), depsgraph=dg)
    return (ob.matrix_world @ loc).z if ok else None

# the wall's centre line, west to east (core_grounds.json), and the slab's other edges as before
WALL = [(-69.34, 151.7), (-63.48, 151.07), (-60.88, 151.34), (-59.59, 147.62), (-61.54, 147.0), (-59.1, 140.57),
        (-41.96, 133.76), (-39.46, 134.41), (-40.51, 137.14), (-41.17, 139.22), (-38.05, 140.26), (-34.34, 137.62)]
XW = -70.2
def south_y(x):
    if x <= -66.0:
        y = 133.25 + (x + 70.0) * (132.8 - 133.25) / 4.0
    else:
        y = 132.8 + (x + 66.0) * (118.7 - 132.8) / 32.0
    return y + 0.3
# west end: carry the wall's first run on to the slab's west edge
(x0, y0), (x1, y1) = WALL[0], WALL[1]
north = [(XW, y0 + (XW - x0) * (y1 - y0) / (x1 - x0))] + WALL
EAST = [(-33.45, 137.0), (-34.6, 131.0), (-36.9, south_y(-36.9))]
south = [(x, south_y(x)) for x in [-36.9 + (XW + 36.9) * k / 22 for k in range(23)]]   # east to west
# outline: wall end -> east edge -> south edge (E->W) -> west edge -> along the wall (W->E) back to the start
ring = [north[-1]] + EAST + south[1:] + north[:-1]
def area2(r):
    return sum(r[i][0] * r[(i + 1) % len(r)][1] - r[(i + 1) % len(r)][0] * r[i][1] for i in range(len(r)))
if area2(ring) < 0:
    ring = ring[::-1]
def inside(x, y, poly=ring):
    c = False; j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]; xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            c = not c
        j = i
    return c

# the height: the plane of the first slab's top (sampled from it before it goes)
SAMP = []
for i in range(0, 40):
    for k in range(0, 40):
        x = -70 + 36 * i / 39; y = 118 + 34 * k / 39
        if inside(x, y):
            z = ray_z(old, x, y)
            if z is not None:
                SAMP.append((x, y, z))
if len(SAMP) < 30:
    raise SystemExit(TAG + " too few samples on the old slab %d" % len(SAMP))
n = len(SAMP); sx = sum(p[0] for p in SAMP) / n; sy = sum(p[1] for p in SAMP) / n; sz = sum(p[2] for p in SAMP) / n
a11 = sum((p[0] - sx) ** 2 for p in SAMP); a12 = sum((p[0] - sx) * (p[1] - sy) for p in SAMP); a22 = sum((p[1] - sy) ** 2 for p in SAMP)
b1 = sum((p[0] - sx) * (p[2] - sz) for p in SAMP); b2 = sum((p[1] - sy) * (p[2] - sz) for p in SAMP)
det = a11 * a22 - a12 * a12
gx = (b1 * a22 - b2 * a12) / det; gy = (a11 * b2 - a12 * b1) / det
CLEAR = 0.07
def slab_z(x, y):
    zp = sz + gx * (x - sx) + gy * (y - sy)
    zt = ray_z(ter, x, y)
    return zp if zt is None else max(zp, zt + CLEAR)

mat = old.data.materials[0] if old.data.materials else bpy.data.materials["WS4_Concrete_walk_broom_nogrid"]
colls = list(old.users_collection)
old_faces = len(old.data.polygons)
me_old = old.data
bpy.data.objects.remove(old)
if me_old.users == 0:
    bpy.data.meshes.remove(me_old)

# ---- build: constrained Delaunay over the outline plus a 2 m grid inside it, so the top follows the ground ----
from mathutils import geometry, Vector as V2
pts = list(ring)
def edge_dist(x, y):
    best = 1e9
    for i in range(len(ring)):
        (ax, ay), (bx, by) = ring[i], ring[(i + 1) % len(ring)]
        dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy
        t = 0 if L == 0 else max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / L))
        best = min(best, math.hypot(x - ax - t * dx, y - ay - t * dy))
    return best
# split long outline edges so the curb and the edge heights follow the ground too
dense = []
for i in range(len(ring)):
    (ax, ay), (bx, by) = ring[i], ring[(i + 1) % len(ring)]
    k = max(1, int(math.hypot(bx - ax, by - ay) / 2.0))
    dense += [(ax + (bx - ax) * j / k, ay + (by - ay) * j / k) for j in range(k)]
grid = [(x, y) for x in [-71 + 2.0 * i for i in range(20)] for y in [116 + 2.0 * j for j in range(20)]
        if inside(x, y) and edge_dist(x, y) > 0.6]
coords = [V2((x, y)) for (x, y) in dense + grid]
cdt = geometry.delaunay_2d_cdt(coords, [], [list(range(len(dense)))], 2, 1e-5)
cv, ce, cf = cdt[0], cdt[1], cdt[2]
bm = bmesh.new()
bv = [bm.verts.new((c.x, c.y, slab_z(c.x, c.y))) for c in cv]
for f in cf:
    if len(f) >= 3:
        try:
            bm.faces.new([bv[i] for i in f])
        except ValueError:
            pass
for v in [v for v in bm.verts if not v.link_faces]:
    bm.verts.remove(v)
# curb face all round, down into the ground (hidden inside the wall on the north side)
bnd = [e for e in bm.edges if e.is_boundary]
for e in bnd:
    a, b = e.verts
    za = min(a.co.z, (ray_z(ter, a.co.x, a.co.y) or a.co.z)) - 0.08
    zb = min(b.co.z, (ray_z(ter, b.co.x, b.co.y) or b.co.z)) - 0.08
    la = bm.verts.new((a.co.x, a.co.y, za)); lb = bm.verts.new((b.co.x, b.co.y, zb))
    bm.faces.new([b, a, la, lb])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
for g in bm.faces:
    if abs(g.normal.z) > 0.5 and g.normal.z < 0:
        g.normal_flip()
uvl = bm.loops.layers.uv.new("UVMap")
for g in bm.faces:
    for l in g.loops:
        l[uvl].uv = (l.vert.co.x, l.vert.co.y)
me = bpy.data.meshes.new(NAME)
bm.to_mesh(me); bm.free()
ob = bpy.data.objects.new(NAME, me)
me.materials.append(mat)
for c in colls:
    c.objects.link(ob)
dg.update()

# ---- checks: ground through the top, and nothing past the wall ----
poke = checked = past = 0
for i in range(0, 120):
    for k in range(0, 100):
        x = -70.1 + 36 * i / 119; y = 117 + 35 * k / 99
        zs = ray_z(ob, x, y)
        if inside(x, y):
            checked += 1
            zt = ray_z(ter, x, y)
            if zs is None or (zt is not None and zt > zs - 0.01):
                poke += 1
        elif zs is not None and zs > (ray_z(ter, x, y) or -1e9) + 0.02:
            past += 1
print(TAG, "old slab faces", old_faces, "new faces", len(me.polygons), "plane z0 %.2f gx %.4f gy %.4f" % (sz, gx, gy))
print(TAG, "ground through the top", poke, "of", checked, "top points outside the outline", past)
