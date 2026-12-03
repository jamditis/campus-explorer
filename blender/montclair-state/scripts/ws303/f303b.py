# ws303 f303b (merge208 CHAIN, base meshes): the last segment of the Quad Road walk to the Student Center north door (#348).
# SF_footway_313028550_UNVERIFIED (OSM, 0.3 m slab) runs into the notch where the door is (ws303 f303a), but from y ~350 south
# it lies 0.1-0.7 m under RZ2_SC_LiDAR_ground_patch_UNVERIFIED, so the model shows lawn up to the wall. Here: the footway faces
# with every vertex in x -16..6, y 328..351 (a 5.4 m stub at the door, y 332.9..338.2, and the walk's end cap at y ~350): each
# top/bottom vertex pair there is lifted so the top sits 3 cm over the ground patch (never lowered; the bottom keeps the 0.3 m
# slab). Then the 11 m gap between the stub (y 338.2) and the walk's end (y 349.6..350.4), which the 2020 NJ ortho shows
# paved all the way, is bridged with the same slab (8 sections, top = the larger of the straight line between the two ends
# and the ground patch + 3 cm; walls on both sides and a bottom; same material). The ground patch is not touched. No vertex
# outside the box moves.
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TAG = 'F303B'; OB = bpy.data.objects
fw = OB['SF_footway_313028550_UNVERIFIED']; gp = OB['RZ2_SC_LiDAR_ground_patch_UNVERIFIED']
X0, X1, Y0, Y1 = -16.0, 6.0, 328.0, 351.0
gm = gp.data; gw = gp.matrix_world
T = BVHTree.FromPolygons([gw @ v.co for v in gm.vertices], [tuple(p.vertices) for p in gm.polygons])
mw = fw.matrix_world; inv = mw.inverted()
bm = bmesh.new(); bm.from_mesh(fw.data)
inb = lambda w: X0 < w.x < X1 and Y0 < w.y < Y1
before_out = {v.index: (mw @ v.co).copy() for v in bm.verts if not inb(mw @ v.co)}
faces = [f for f in bm.faces if all(inb(mw @ v.co) for v in f.verts)]
print(TAG, 'faces in box', len(faces))
# pair vertices by xy (1 cm)
groups = {}
for v in {v for f in faces for v in f.verts}:
    w = mw @ v.co; groups.setdefault((round(w.x, 2), round(w.y, 2)), []).append(v)
lift = 0; mx = 0.0
for k, vs in groups.items():
    top = max((mw @ v.co).z for v in vs)
    h = T.ray_cast(Vector((k[0], k[1], 170)), Vector((0, 0, -1)))
    if h[0] is None: continue
    d = h[0].z + 0.03 - top
    if d <= 0: continue
    for v in vs:
        w = mw @ v.co; w.z += d; v.co = inv @ w
    lift += 1; mx = max(mx, d)
def top_at(x, y):
    vs = [v for v in bm.verts if inb(mw @ v.co)]
    v = min(vs, key=lambda v: ((mw @ v.co).x - x) ** 2 + ((mw @ v.co).y - y) ** 2 - 1e-3 * (mw @ v.co).z)
    w = mw @ v.co; assert (Vector((w.x, w.y)) - Vector((x, y))).length < 0.05, (x, y, w)
    return w.copy()
# stub top section (W, E) and the walk's end section (W, E)
SW, SE = top_at(-6.75, 338.21), top_at(-4.91, 337.43)
MW, ME = top_at(-2.12, 349.62), top_at(-0.30, 350.44)
N = 8; secs = []
for k in range(N + 1):
    f = k / N; sec = []
    for a, b in ((SW, MW), (SE, ME)):
        p = a.lerp(b, f)
        h = T.ray_cast(Vector((p.x, p.y, 170)), Vector((0, 0, -1)))
        z = max(p.z, h[0].z + 0.03) if h[0] else p.z
        sec.append((bm.verts.new(inv @ Vector((p.x, p.y, z))), bm.verts.new(inv @ Vector((p.x, p.y, z - 0.3)))))
    secs.append(sec)
mi = list(fw.data.materials).index(fw.data.materials[0])
nf = 0
for k in range(N):
    (wt0, wb0), (et0, eb0) = secs[k]; (wt1, wb1), (et1, eb1) = secs[k + 1]
    for q in ((wt0, et0, et1, wt1), (wb0, wb1, eb1, eb0), (wt0, wt1, wb1, wb0), (et0, eb0, eb1, et1)):
        fc = bm.faces.new(q); fc.material_index = mi; nf += 1
bm.normal_update()
print(TAG, 'bridge', 'stub top z', round(SW.z, 3), round(SE.z, 3), 'walk end z', round(MW.z, 3), round(ME.z, 3), 'faces', nf)
bm.to_mesh(fw.data); bm.free(); fw.data.update()
after = {i: (mw @ v.co) for i, v in enumerate(fw.data.vertices)}
# outside-box check: every vertex that was outside still exists with the same position (indices of old verts are kept by bisect)
bad = sum(1 for i, w in before_out.items() if (after[i] - w).length > 0.001)
print(TAG, 'xy groups lifted', lift, 'max lift', round(mx, 3), 'outside verts moved', bad, 'verts', len(fw.data.vertices))
assert bad == 0
