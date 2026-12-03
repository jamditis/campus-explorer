# ws303 probe C (no save): surfaces under points outside / inside the Student Center north doorway (evaluated, modifiers on
# near the door only, probe279b-style). Prints the top 3 hits per point (z, object).
import bpy, os, json, math
from bpy.app.handlers import persistent
from mathutils import Vector
from mathutils.bvhtree import BVHTree
D = [d for d in json.load(open(os.environ['DOORS'])) if d['id'] == os.environ.get('ID', 'studentcenter2')][0]
C = Vector((D['x'], D['y'], 0)); R = 14
def near(o):
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return min(v.x for v in bb) - R <= C.x <= max(v.x for v in bb) + R and min(v.y for v in bb) - R <= C.y <= max(v.y for v in bb) + R
@persistent
def _off(*a):
    for o in bpy.data.objects:
        if not near(o):
            for m in o.modifiers: m.show_viewport = False
bpy.app.handlers.load_post.append(_off)
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
dg = bpy.context.evaluated_depsgraph_get(); T = {}
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render or o.name.startswith('T_') or not near(o): continue
    e = o.evaluated_get(dg); me = e.to_mesh(); mw = o.matrix_world
    vs = [mw @ v.co for v in me.vertices]
    if vs: T[o.name] = BVHTree.FromPolygons(vs, [tuple(p.vertices) for p in me.polygons])
    e.to_mesh_clear()
n = Vector((math.sin(math.radians(D['facing'])), math.cos(math.radians(D['facing'])), 0)); t = Vector((-n.y, n.x, 0))
for dd in (-0.3, 0.1, 0.3, 0.6, 1.0, 1.5, 2.0, 3.0, 5.0, 8.0):
    for u in (-0.8, 0, 0.8):
        p = C + n * dd + t * u
        hs = []
        for k, b in T.items():
            h = b.ray_cast(Vector((p.x, p.y, D['sill'] + 3)), Vector((0, 0, -1)))
            if h[0] is not None: hs.append((round(h[0].z, 3), k[:40]))
        print('P303C d %.1f u %.1f' % (dd, u), sorted(hs, reverse=True)[:3])
