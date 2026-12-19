# CHAIN: Finley north plaza becomes one clean slab.
# The old plaza (part of "Footpaths_OSM") draped into the lawn bowl north of
# Finley, so it read as a cracked sheet with a torn lawn edge. This replaces it
# with one concrete slab: straight south, west and east edges, a true-arc north
# edge along the bowl rim, and a curb face down to the lawn.
import bpy, bmesh, math
from mathutils import Vector

TAG = "FCM_FINLEY_WALK"
need_obj = ["Footpaths_OSM", "Terrain_LiDAR_DTM_1m", "PB2_walk_lawn_fillet_UNVERIFIED",
            "Footpath control + expansion joints (3h)"]
need_mat = ["WS4_Concrete_walk_broom_nogrid"]
miss = [n for n in need_obj if n not in bpy.data.objects] + [n for n in need_mat if n not in bpy.data.materials]
if miss:
    raise SystemExit(TAG + " missing " + repr(miss))
NAME = "CM_Finley_N_plaza_slab_UNVERIFIED"
if NAME in bpy.data.objects:
    raise SystemExit(TAG + " already applied")

fp = bpy.data.objects["Footpaths_OSM"]
ter = bpy.data.objects["Terrain_LiDAR_DTM_1m"]
fil = bpy.data.objects["PB2_walk_lawn_fillet_UNVERIFIED"]
jts = bpy.data.objects["Footpath control + expansion joints (3h)"]
MAT = bpy.data.materials["WS4_Concrete_walk_broom_nogrid"]
dg = bpy.context.evaluated_depsgraph_get()

# ---- plan outline (model metres) ----
XW, XC, XD, XE = -70.2, -62.0, -58.5, -37.0
YTOP = 151.0
ARC_C, ARC_R = (-46.5, 155.5), 18.0
def arc_y(x):
    return ARC_C[1] - math.sqrt(ARC_R ** 2 - (x - ARC_C[0]) ** 2)
def south_y(x):
    if x <= -66.0:
        y = 133.25 + (x + 70.0) * (132.8 - 133.25) / 4.0
    else:
        y = 132.8 + (x + 66.0) * (118.7 - 132.8) / 32.0
    return y + 0.3
def top_y(x):
    if x <= XC:
        return YTOP
    if x <= XD:
        return YTOP + (x - XC) * (arc_y(XD) - YTOP) / (XD - XC)
    return arc_y(x)
# The old plaza's straight edge into the north-east path runs from F back to the
# north-west; the arc ends where it meets that line (E), so the corner is clean.
FX, FY = -33.55, 137.05
LS = (140.26 - FY) / (-38.04 - FX)          # slope of that old edge
def line_y(x):
    return FY + (x - FX) * LS
lo_, hi_ = -40.0, -35.0
for _ in range(60):
    m_ = (lo_ + hi_) / 2
    if arc_y(m_) < line_y(m_):
        lo_ = m_
    else:
        hi_ = m_
XE = (lo_ + hi_) / 2
# east edge polyline, north to south: E (arc end) -> F -> G -> H (on south line)
EAST = [(XE, arc_y(XE)), (FX + 0.1, FY - 0.05), (-34.6, 131.0), (-36.9, south_y(-36.9))]
def north_y(x):
    return top_y(x) if x <= XE else line_y(x)
def ne_path_west_x(y):
    # west edge of the north-east path, from F towards (-28.17, 149.38)
    return FX + (y - FY) * (-28.17 - FX) / (149.38 - FY)

def lin(a, b, n):
    return [a + (b - a) * i / n for i in range(n + 1)]
XS = lin(XW, XC, 7)[:-1] + lin(XC, XD, 3)[:-1] + lin(XD, XE, 18)
ROWS = 16

def polyline_resample(pts, n):
    seg = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    L = sum(seg); out = []
    for k in range(n + 1):
        t = L * k / n; i = 0
        while i < len(seg) - 1 and t > seg[i]:
            t -= seg[i]; i += 1
        f = t / seg[i] if seg[i] else 0
        out.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f))
    return out

# columns of plan points, each from south (row 0) to north (row ROWS)
cols = []
for x in XS:
    y0, y1 = south_y(x), top_y(x)
    cols.append([(x, y0 + (y1 - y0) * r / ROWS) for r in range(ROWS + 1)])
east = list(reversed(polyline_resample(EAST, ROWS)))   # south -> north
mid = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(cols[-1], east)]
cols += [mid, east]

# outline ring (counter-clockwise): south edge W->E, east edge S->N, north edge E->W, west edge N->S
ring = [c[0] for c in cols] + [p for p in cols[-1][1:]] + [c[-1] for c in reversed(cols[:-1])] + [p for p in reversed(cols[0][1:-1])]
def inside(x, y, poly=ring):
    c = False; j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]; xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            c = not c
        j = i
    return c

# ---- heights ----
def ray_z(ob, x, y):
    inv = ob.matrix_world.inverted()
    ok, loc, n, i = ob.ray_cast(inv @ Vector((x, y, 400.0)), Vector((0, 0, -1)), depsgraph=dg)
    return (ob.matrix_world @ loc).z if ok else None
def ter_z(x, y):
    return ray_z(ter, x, y)   # None where the terrain has a hole under the old walk
# least-squares plane through the old walk where it sat on the level part of the plaza
S = []
for c in cols[::2]:
    for (x, y) in c[1:-1:2]:
        zw, zt = ray_z(fp, x, y), ter_z(x, y)
        if zw is not None and zw > 138.3 and (zt is None or zw > zt - 0.02):
            S.append((x, y, zw))
if len(S) < 20:
    raise SystemExit(TAG + " too few walk samples %d" % len(S))
n = len(S); sx = sum(p[0] for p in S) / n; sy = sum(p[1] for p in S) / n; sz = sum(p[2] for p in S) / n
a11 = sum((p[0] - sx) ** 2 for p in S); a12 = sum((p[0] - sx) * (p[1] - sy) for p in S); a22 = sum((p[1] - sy) ** 2 for p in S)
b1 = sum((p[0] - sx) * (p[2] - sz) for p in S); b2 = sum((p[1] - sy) * (p[2] - sz) for p in S)
det = a11 * a22 - a12 * a12
gx = (b1 * a22 - b2 * a12) / det; gy = (a11 * b2 - a12 * b1) / det
plane = lambda x, y: sz + gx * (x - sx) + gy * (y - sy) + 0.03
CLEAR = 0.07
def slab_z(x, y):
    zt = ter_z(x, y)
    return plane(x, y) if zt is None else max(plane(x, y), zt + CLEAR)

# ---- UV: same planar map the old walk used (affine fit world xy -> uv) ----
uvl = fp.data.uv_layers.active
U = []
if uvl:
    mw = fp.matrix_world
    for p in fp.data.polygons:
        c = mw @ p.center
        if inside(c.x, c.y):
            for li in p.loop_indices:
                v = mw @ fp.data.vertices[fp.data.loops[li].vertex_index].co
                U.append((v.x, v.y, uvl.data[li].uv[0], uvl.data[li].uv[1]))
def fit_affine(k):
    # uv_k = a*x + b*y + c
    m = [[0.0] * 3 for _ in range(3)]; r = [0.0] * 3
    for x, y, u, v in U:
        row = (x, y, 1.0); t = (u, v)[k]
        for i in range(3):
            r[i] += row[i] * t
            for j in range(3):
                m[i][j] += row[i] * row[j]
    # solve 3x3
    import copy
    A = copy.deepcopy(m); B = r[:]
    for i in range(3):
        piv = max(range(i, 3), key=lambda q: abs(A[q][i])); A[i], A[piv] = A[piv], A[i]; B[i], B[piv] = B[piv], B[i]
        for q in range(i + 1, 3):
            f = A[q][i] / A[i][i]
            for j in range(i, 3):
                A[q][j] -= f * A[i][j]
            B[q] -= f * B[i]
    s = [0.0] * 3
    for i in (2, 1, 0):
        s[i] = (B[i] - sum(A[i][j] * s[j] for j in range(i + 1, 3))) / A[i][i]
    return s
if len(U) >= 6:
    CU, CV = fit_affine(0), fit_affine(1)
    uv_of = lambda x, y: (CU[0] * x + CU[1] * y + CU[2], CV[0] * x + CV[1] * y + CV[2])
    uv_err = max(math.hypot(*(a - b for a, b in zip(uv_of(x, y), (u, v)))) for x, y, u, v in U)
else:
    uv_of = lambda x, y: (x, y); uv_err = -1

# ---- delete old faces under and beyond the slab ----
def beyond_north(x, y):
    # north of the new north edge, inside the old plaza's span, west of the north-east path
    return (XW + 0.2 <= x <= FX + 0.2 and y > north_y(x) and y < 153.5
            and x < ne_path_west_x(y) - 0.2)
def strip(ob, test):
    bm = bmesh.new(); bm.from_mesh(ob.data); mw = ob.matrix_world
    kill = [f for f in bm.faces if test([(mw @ v.co) for v in f.verts], mw @ f.calc_center_median())]
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bm.to_mesh(ob.data); bm.free(); ob.data.update()
    return len(kill)
def fp_test(vs, c):
    if all(inside(v.x, v.y) for v in vs):
        return True
    # faces that reach past the north edge (the old torn edge and the fold into the bowl)
    return any(beyond_north(v.x, v.y) for v in vs) and (inside(c.x, c.y) or beyond_north(c.x, c.y))
k_fp = strip(fp, fp_test)
k_jt = strip(jts, lambda vs, c: inside(c.x, c.y) or beyond_north(c.x, c.y))
k_fl = strip(fil, lambda vs, c: inside(c.x, c.y) or (beyond_north(c.x, c.y) and c.y < north_y(min(max(c.x, XW), FX)) + 1.5))

# ---- build the slab ----
me = bpy.data.meshes.new(NAME)
bm = bmesh.new()
uvb = bm.loops.layers.uv.new(uvl.name if uvl else "UVMap")
grid = [[bm.verts.new((x, y, slab_z(x, y))) for (x, y) in c] for c in cols]
def face(vs):
    f = bm.faces.new(vs)
    for lp in f.loops:
        lp[uvb].uv = uv_of(lp.vert.co.x, lp.vert.co.y)
    return f
for i in range(len(grid) - 1):
    for r in range(ROWS):
        face([grid[i][r], grid[i + 1][r], grid[i + 1][r + 1], grid[i][r + 1]])
# curb face all round the edge, down into the ground
edge = [g[0] for g in grid] + grid[-1][1:] + [g[-1] for g in reversed(grid[:-1])] + list(reversed(grid[0][1:-1]))
low = [bm.verts.new((v.co.x, v.co.y, min(v.co.z, ter_z(v.co.x, v.co.y) or v.co.z) - 0.08)) for v in edge]
for i in range(len(edge)):
    j = (i + 1) % len(edge)
    face([edge[j], edge[i], low[i], low[j]])
bm.normal_update()
bm.to_mesh(me); bm.free()
ob = bpy.data.objects.new(NAME, me)
me.materials.append(MAT)
for c in fp.users_collection:
    c.objects.link(ob)
dg.update()

# ---- checks: lawn showing through, holes ----
poke = 0; checked = 0; worst = -9
for i in range(len(XS) - 1):
    for t in (0.25, 0.5, 0.75):
        x = XS[i] + (XS[i + 1] - XS[i]) * t
        for r in range(1, 4 * ROWS):
            y = south_y(x) + (top_y(x) - south_y(x)) * r / (4 * ROWS)
            zs = ray_z(ob, x, y); zt = ter_z(x, y)
            checked += 1
            if zs is None or (zt is not None and zt > zs - 0.01):
                poke += 1
            if zs is not None and zt is not None:
                worst = max(worst, zt - zs)
print(TAG, "old walk faces removed", k_fp, "joint faces", k_jt, "fillet faces", k_fl)
print(TAG, "slab faces", len(me.polygons), "plane n", n, "z0 %.2f gx %.4f gy %.4f" % (sz, gx, gy),
      "uv samples", len(U), "uv err %.3f" % uv_err)
print(TAG, "terrain above slab", poke, "of", checked, "worst %.3f" % worst, "arc R", ARC_R, "north edge x", XD, XE)
