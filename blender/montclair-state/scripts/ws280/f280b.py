# ws280 f280b (merge208 CHAIN, base meshes): the Balance Kitchen massing's inner walls go below the rough interior's ceiling.
# ws134 (main134d.py) builds the massing as three roof zones (W wing 129.85, main 130.75, S strip 128.75), each a closed box, so
# the walls where two zones meet run from their roofs down to the ground inside the building. The interior plan
# (blender/scripted/balancekitchen/interior.json) is one open floor at 125.40 under a 128.30 ceiling; those walls would stand
# across it. Every vertical face of the massing whose centre lies more than INSET inside the plan's outline is bisected at
# ZCUT and its part below goes. Perimeter faces and everything above ZCUT stay (checked: no vertex outside that region moves).
import bpy, bmesh, json, os
from mathutils import Vector, kdtree
TAG = 'F280B'; OB = bpy.data.objects
NAME = 'WS134_Balance_Kitchen_Freeman_dining_massing'; ZCUT = 128.30; INSET = 0.3
PLAN = '/workspace/nj-scenes/montclair-state/scripts/ws280/bk_outline280.json'
ring = [Vector((x, y)) for x, y in json.load(open(PLAN))]
def inside(p):
    c = False
    for i in range(len(ring)):
        a, b = ring[i], ring[i - 1]
        if (a.y > p.y) != (b.y > p.y) and p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x: c = not c
    return c
def edge_dist(p):
    best = 1e9
    for i in range(len(ring)):
        a, b = ring[i], ring[i - 1]; ab = b - a; t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
        best = min(best, (p - (a + ab * t)).length)
    return best
o = next(x for x in OB if x.name.startswith(NAME))
me = o.data; mw = o.matrix_world
inner = lambda c: inside(c.to_2d()) and edge_dist(c.to_2d()) > INSET
bm = bmesh.new(); bm.from_mesh(me); bm.transform(mw)
before = [v.co.copy().freeze() for v in bm.verts if not (inner(v.co) and v.co.z < ZCUT + 0.01)]
def both_sides(f):  # an inner wall has building on both sides; a facade stretch has open air on one
    c = f.calc_center_median(); n = f.normal.copy(); n.z = 0; n.normalize()
    return inside((c + n).to_2d()) and inside((c - n).to_2d())
walls = [f for f in bm.faces if abs(f.normal.z) < 0.2 and inner(f.calc_center_median()) and both_sides(f) and min(v.co.z for v in f.verts) < ZCUT]
for f in walls:
    c = f.calc_center_median(); print(TAG, 'inner wall at (%.1f, %.1f) z %.2f..%.2f area %.1f' % (c.x, c.y, min(v.co.z for v in f.verts), max(v.co.z for v in f.verts), f.calc_area()), flush=True)
print(TAG, o.name, 'inner wall faces', len(walls), 'area %.1f' % sum(f.calc_area() for f in walls), flush=True)
if walls:
    g = walls + list({e for f in walls for e in f.edges}) + list({v for f in walls for v in f.verts})
    bmesh.ops.bisect_plane(bm, geom=g, plane_co=Vector((0, 0, ZCUT)), plane_no=Vector((0, 0, 1)), dist=0.0005)
low = [f for f in bm.faces if abs(f.normal.z) < 0.2 and inner(f.calc_center_median()) and both_sides(f) and max(v.co.z for v in f.verts) <= ZCUT + 0.001]
area = sum(f.calc_area() for f in low)
bmesh.ops.delete(bm, geom=low, context='FACES')
after = [v.co.copy().freeze() for v in bm.verts]
kd = kdtree.KDTree(len(after))
for i, c in enumerate(after): kd.insert(c, i)
kd.balance()
miss = [c for c in before if kd.find(c)[2] > 0.001]
print(TAG, 'faces removed', len(low), 'area %.1f' % area, 'verts kept', not miss, flush=True)
if not low or miss:
    raise SystemExit(TAG + ' refused: nothing removed or vertices outside the inner walls moved')
bm.transform(mw.inverted()); bm.to_mesh(me); bm.free(); me.update()
