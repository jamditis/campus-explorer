# ws304 f304a (merge208 CHAIN, base meshes): UNIFY W73 rest, Student Center north lawn.
# (1) SF_footway_313028552_UNVERIFIED (the diagonal walk past the W wing's NW corner) lies 0-5 cm under
#     RZ2_SC_LiDAR_ground_patch_UNVERIFIED from y ~347 to ~353, so the lawn cuts it into a tapering wedge. Every top/bottom
#     vertex pair in x -30..-12, y 336..358 is lifted so the top sits 3 cm over the ground patch (never lowered; 0.3 m slab kept).
# (2) SF_footway_313028550_UNVERIFIED's end section inside the north door notch sits up to ~4 cm above the 140.55 threshold:
#     pairs within 1.3 m of the door centre whose top is above 140.545 are lowered to 140.545 (bottom by the same amount).
# (3) The 2020 NJ ortho shows dark mulch planting beds (with trees) between the walks north of the face, modelled as lawn.
#     New object WS304_SC_N_planting_beds_mulch_ortho2020_UNVERIFIED: two beds bounded by the walk centrelines and the face,
#     constrained-Delaunay on a 0.4 m grid, draped 1.5 cm over the ground patch (walks sit 3 cm+ over it and cover the edges),
#     material WS87_median_mulch_dark_JOEphoto. Trees/shrubs in the beds are NOT added (species/positions unverified).
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
TAG = 'F304A'; OB = bpy.data.objects
gp = OB['RZ2_SC_LiDAR_ground_patch_UNVERIFIED']; gm = gp.data; gw = gp.matrix_world
T = BVHTree.FromPolygons([gw @ v.co for v in gm.vertices], [tuple(p.vertices) for p in gm.polygons])
def gz(x, y):
    h = T.ray_cast(Vector((x, y, 170)), Vector((0, 0, -1))); return h[0].z if h[0] else None
def pairs(o, inb):
    mw = o.matrix_world; g = {}
    for v in o.data.vertices:
        w = mw @ v.co
        if inb(w): g.setdefault((round(w.x, 2), round(w.y, 2)), []).append(v)
    return mw, mw.inverted(), g
# (1)
fw = OB['SF_footway_313028552_UNVERIFIED']
mw, inv, g = pairs(fw, lambda w: -30 < w.x < -12 and 336 < w.y < 358)
n = 0; mx = 0.0
for k, vs in g.items():
    top = max((mw @ v.co).z for v in vs); z = gz(*k)
    if z is None: continue
    d = z + 0.03 - top
    if d <= 0: continue
    for v in vs:
        w = mw @ v.co; w.z += d; v.co = inv @ w
    n += 1; mx = max(mx, d)
fw.data.update(); print(TAG, '552 pairs lifted', n, 'of', len(g), 'max', round(mx, 3))
# (2)
D = Vector((-7.67, 333.28)); TH = 140.545
fd = OB['SF_footway_313028550_UNVERIFIED']
mw, inv, g = pairs(fd, lambda w: (Vector((w.x, w.y)) - D).length < 1.3)
n = 0
for k, vs in g.items():
    top = max((mw @ v.co).z for v in vs); d = top - TH
    if d <= 0: continue
    for v in vs:
        w = mw @ v.co; w.z -= d; v.co = inv @ w
    n += 1; print(TAG, '550 lowered', k, round(d, 3))
fd.data.update(); print(TAG, '550 pairs lowered', n, 'of', len(g))
# (3)
BEDS = {'S': [(-26.7, 341.6), (-15.6, 355.4), (-13.9, 355.15), (-8.6, 349.4), (-6.0, 349.6), (-5.0, 343.0), (-6.6, 338.5),
              (-7.4, 335.0), (-8.6, 334.6), (-25.0, 340.4)],
        'N': [(-15.0, 356.5), (-15.0, 358.4), (-7.6, 358.4), (-7.4, 352.0), (-6.0, 349.6), (-8.6, 349.4), (-13.9, 355.15)]}
def inside(p, P):
    c = False; j = len(P) - 1
    for i in range(len(P)):
        if (P[i][1] > p[1]) != (P[j][1] > p[1]) and p[0] < (P[j][0] - P[i][0]) * (p[1] - P[i][1]) / (P[j][1] - P[i][1]) + P[i][0]: c = not c
        j = i
    return c
bm = bmesh.new(); nt = 0
for name, P in BEDS.items():
    pts = [Vector(p) for p in P]; S = 0.4
    # densify the boundary to 0.4 m so the drape follows the ground along the edges
    bnd = []
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]; m = max(1, int((b - a).length / S))
        bnd += [a.lerp(b, t / m) for t in range(m)]
    x0 = min(p.x for p in pts); x1 = max(p.x for p in pts); y0 = min(p.y for p in pts); y1 = max(p.y for p in pts)
    grid = []
    y = y0 + S / 2
    while y < y1:
        x = x0 + S / 2
        while x < x1:
            if inside((x, y), P) and min((Vector((x, y)) - q).length for q in bnd) > 0.15: grid.append(Vector((x, y)))
            x += S
        y += S
    V = bnd + grid; E = [(i, (i + 1) % len(bnd)) for i in range(len(bnd))]
    vo, eo, fo, _, _, _ = delaunay_2d_cdt(V, E, [], 0, 1e-6)
    zs = [gz(p.x, p.y) for p in vo]
    bv = [bm.verts.new((p.x, p.y, (z if z is not None else 0) + 0.015)) for p, z in zip(vo, zs)]
    k = 0
    for f in fo:
        c = sum((vo[i] for i in f), Vector((0, 0))) / len(f)
        if not inside((c.x, c.y), P) or any(zs[i] is None for i in f): continue
        bm.faces.new([bv[i] for i in f]); k += 1
    nt += k; print(TAG, 'bed', name, 'tris', k, 'verts', len(vo), 'nohit', sum(1 for z in zs if z is None))
for v in [v for v in bm.verts if not v.link_faces]: bm.verts.remove(v)
me = bpy.data.meshes.new('WS304_SC_N_planting_beds_mulch_ortho2020_UNVERIFIED'); bm.to_mesh(me); bm.free()
for p in me.polygons: p.use_smooth = True
me.materials.append(bpy.data.materials['WS87_median_mulch_dark_JOEphoto'])
ob = bpy.data.objects.new(me.name, me)
for c in gp.users_collection: c.objects.link(ob)
print(TAG, 'beds object', ob.name, 'tris', nt, 'area m2', round(sum(p.area for p in me.polygons), 1))
