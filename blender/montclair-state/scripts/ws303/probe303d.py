# ws303 probe303d = ws279 probe279d with the ray offsets at u -0.5, 0, 0.5 (for the 1.4 m door; f279a doors keep +-0.7). (no save): is each cut doorway clear in the evaluated model (modifiers on near the doors)? 21 rays per door
# (u -0.7, 0, 0.7 along the face x 0.1 .. 2.3 m above the sill) run inward from 3 m outside the centre to the plan's lining
# (din, doors279.json); every rendered mesh they meet is listed (trees, T_*, are skipped). CLEAR when none meets any.
import bpy, os, json, math
from bpy.app.handlers import persistent
from mathutils import Vector
from mathutils.bvhtree import BVHTree
DL = json.load(open(os.environ['DOORS'])); IDS = os.environ['IDS'].split(',')
DOORS = [d for d in DL if d['id'] in IDS]
def near(o, r=8.0):
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = [min(v[i] for v in bb) for i in range(3)]; hi = [max(v[i] for v in bb) for i in range(3)]
    if hi[0] - lo[0] > 400 or hi[1] - lo[1] > 400: return []
    return [d['id'] for d in DOORS if lo[0] - r <= d['x'] <= hi[0] + r and lo[1] - r <= d['y'] <= hi[1] + r and lo[2] - 3 <= d['sill'] <= hi[2] + 1]
@persistent
def _off(*a):
    for o in bpy.data.objects:
        if not near(o):
            for m in o.modifiers: m.show_viewport = False
bpy.app.handlers.load_post.append(_off)
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
dg = bpy.context.evaluated_depsgraph_get()
for d in DOORS:
    n = Vector((math.sin(math.radians(d['facing'])), math.cos(math.radians(d['facing'])), 0)); t = Vector((-n.y, n.x, 0))
    C = Vector((d['x'], d['y'], 0)); reach = 3.0 + d['din'] - 0.02
    trees = [(o, BVHTree.FromObject(o, dg)) for o in bpy.data.objects
             if o.type == 'MESH' and not o.hide_render and not o.name.startswith('T_') and d['id'] in near(o)]
    hits = []
    for u in (-0.5, 0.0, 0.5):
        for h in (0.1, 0.3, 0.7, 1.2, 1.7, 2.1, 2.3):
            org = C + t * u + n * 3.0; org.z = d['sill'] + h
            for o, tr in trees:
                mi = o.matrix_world.inverted(); lo_ = mi @ org; ld = mi.to_3x3() @ -n; s = ld.length; ld.normalize()
                loc, nor, fi, dist = tr.ray_cast(lo_, ld, reach * s)
                if loc is not None:
                    hits.append((u, h, round(((o.matrix_world @ loc) - C).dot(n), 2), o.name[:50]))
    print('P279D', d['id'], 'CLEAR' if not hits else 'BLOCKED', hits[:8], flush=True)
print('P279D done', flush=True)
