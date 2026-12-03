# ws303 f303c (merge208 CHAIN, base meshes; UNIFY W73): fill the hole in RZ2_SC_LiDAR_ground_patch_UNVERIFIED north of the
# Student Center's west wing (probe303f: x ~-24..-16, y ~332..346, where Context_skirt_3DEP_ortho_4km shows 0.1-0.2 m lower).
# On a 0.25 m grid over x -30..-8, y 328..350, every cell whose centre misses the patch (vertical ray) and is not under the
# Student Center's L0/L1 roofs (the patch leaves the footprint out on purpose; the wall covers cells that straddle it) gets a quad
# added to the patch mesh itself (so it exports in the patch's tile with the planned chunk), corners at the patch height:
# a ray hit where there is one, else inverse-distance from the 8 nearest patch vertices (xy), minus 1 cm. 'ortho' UVs from an
# affine fit of the patch's own UVs to x, y (residual printed). Nothing else changes.
import bpy, bmesh
from mathutils import Vector, kdtree
from mathutils.bvhtree import BVHTree
TAG = 'F303C'
P = bpy.data.objects['RZ2_SC_LiDAR_ground_patch_UNVERIFIED']; me = P.data; mw = P.matrix_world; inv = mw.inverted()
X0, X1, Y0, Y1, S = -30.0, -8.0, 328.0, 350.0, 0.25
W = [mw @ v.co for v in me.vertices]
T = BVHTree.FromPolygons(W, [tuple(p.vertices) for p in me.polygons])
kd = kdtree.KDTree(len(W))
for i, w in enumerate(W): kd.insert(Vector((w.x, w.y, 0)), i)
kd.balance()
# affine fit of the 'ortho' UVs: u, v = A @ (x, y, 1)
uvl = me.uv_layers['ortho'].data
import numpy as np
rows = []; tu = []; tv = []
for p in me.polygons:
    for li, vi in zip(p.loop_indices, p.vertices):
        w = W[vi]; rows.append((w.x, w.y, 1.0)); tu.append(uvl[li].uv[0]); tv.append(uvl[li].uv[1])
A = np.array(rows); cu = np.linalg.lstsq(A, np.array(tu), rcond=None)[0]; cv = np.linalg.lstsq(A, np.array(tv), rcond=None)[0]
res = max(float(np.abs(A @ cu - np.array(tu)).max()), float(np.abs(A @ cv - np.array(tv)).max()))
print(TAG, 'uv affine residual', round(res, 6))
BLD = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(('StudentCenter L0_low', 'StudentCenter L1_high'))]
BT = [BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons]) for o in BLD]
def under_roof(x, y, m=0.0):
    return any(t.ray_cast(Vector((x + dx, y + dy, 200)), Vector((0, 0, -1)))[0] is not None for t in BT for dx, dy in ((0, 0), (m, 0), (-m, 0), (0, m), (0, -m)))
def hit(x, y):
    h = T.ray_cast(Vector((x, y, 200)), Vector((0, 0, -1)))
    return h[0].z if h[0] is not None else None
def zat(x, y):
    z = hit(x, y)
    if z is not None: return z - 0.01
    ns = kd.find_n(Vector((x, y, 0)), 8); ws = [1.0 / max(d, 0.05) ** 2 for _, _, d in ns]
    return sum(W[i].z * wt for (_, i, _), wt in zip(ns, ws)) / sum(ws) - 0.01
nx = int(round((X1 - X0) / S)); ny = int(round((Y1 - Y0) / S))
cells = []
for i in range(nx):
    for j in range(ny):
        x0 = X0 + i * S; y0 = Y0 + j * S
        pts = [(x0 + S / 2, y0 + S / 2), (x0, y0), (x0 + S, y0), (x0 + S, y0 + S), (x0, y0 + S)]
        if hit(*pts[0]) is None and not under_roof(*pts[0]): cells.append((i, j))
print(TAG, 'hole cells', len(cells))
if cells:
    xs = [X0 + i * S for i, _ in cells]; ys = [Y0 + j * S for _, j in cells]
    print(TAG, 'hole extent x', min(xs), max(xs) + S, 'y', min(ys), max(ys) + S)
    bm = bmesh.new(); bm.from_mesh(me); uvb = bm.loops.layers.uv['ortho']
    vmap = {}
    def V(i, j):
        if (i, j) not in vmap:
            x = X0 + i * S; y = Y0 + j * S; vmap[(i, j)] = bm.verts.new(inv @ Vector((x, y, zat(x, y))))
        return vmap[(i, j)]
    zs = []
    for i, j in cells:
        f = bm.faces.new((V(i, j), V(i + 1, j), V(i + 1, j + 1), V(i, j + 1))); f.material_index = 0
        for l in f.loops:
            w = mw @ l.vert.co; l[uvb].uv = (float(cu @ (w.x, w.y, 1.0)), float(cv @ (w.x, w.y, 1.0))); zs.append(w.z)
    bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    print(TAG, 'added faces', len(cells), 'verts', len(vmap), 'z', round(min(zs), 3), round(max(zs), 3), 'patch verts now', len(me.vertices))
