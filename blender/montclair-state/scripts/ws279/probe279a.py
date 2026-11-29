# ws279 probe279a (no save): what each door of ofj-ceinteriors' door list meets in the main file. For every door, rays run
# inward (along -facing) from 4 m outside the listed centre at three offsets along the face and three heights above the sill;
# each ray lists every face it crosses within 8 m (object, depth d from the centre, + = outside, material, facing of the face).
# Modifiers stay on only for objects whose bounds come within 12 m of a door. Objects not rendered (hide_render) are skipped,
# as the export skips them. Each hit object is listed with the main chunk that exports it (web/build/main/chunks.json).
import bpy, os, json, math
from bpy.app.handlers import persistent
from mathutils import Vector
from mathutils.bvhtree import BVHTree
DOORS = json.load(open(os.environ['DOORS']))
CH = json.load(open('/workspace/nj-scenes/web/build/main/chunks.json'))
chunk_of = {n: c for c, v in CH.items() for n in v.get('objects', [])}
def near(o, r=12.0):
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = [min(v[i] for v in bb) for i in range(3)]; hi = [max(v[i] for v in bb) for i in range(3)]
    if hi[0] - lo[0] > 400 or hi[1] - lo[1] > 400: return []
    return [d['id'] for d in DOORS if lo[0] - r <= d['x'] <= hi[0] + r and lo[1] - r <= d['y'] <= hi[1] + r
            and lo[2] - 3 <= d['sill'] <= hi[2] + 1]
@persistent
def _off(*a):
    for o in bpy.data.objects:
        if not near(o):
            for m in o.modifiers: m.show_viewport = False
bpy.app.handlers.load_post.append(_off)
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
dg = bpy.context.evaluated_depsgraph_get()
cand = {}
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render: continue
    for i in near(o, 6.0): cand.setdefault(i, []).append(o)
out = {}
for d in DOORS:
    n = Vector((math.sin(math.radians(d['facing'])), math.cos(math.radians(d['facing'])), 0)); t = Vector((-n.y, n.x, 0))
    C = Vector((d['x'], d['y'], 0))
    trees = []
    for o in cand.get(d['id'], []):
        try:
            tr = BVHTree.FromObject(o, dg); trees.append((o, tr))
        except Exception as e:
            print('P279A bvh fail', o.name, e, flush=True)
    rays = []
    for u in (-0.9, 0.0, 0.9):
        for h in (0.3, 1.2, 2.2):
            org = C + t * u + n * 4.0; org.z = d['sill'] + h
            hits = []
            for o, tr in trees:
                mwi = o.matrix_world.inverted(); lo_ = mwi @ org; ld = (mwi.to_3x3() @ -n).normalized()
                start = lo_; travelled = 0.0
                for _ in range(20):
                    loc, nor, fi, dist = tr.ray_cast(start, ld, 12.0 - travelled)
                    if loc is None: break
                    w = o.matrix_world @ loc; dd = (w - C).dot(n)
                    wn = (o.matrix_world.to_3x3().inverted().transposed() @ nor).normalized()
                    me = o.data; p = me.polygons[fi] if fi < len(me.polygons) and o.modifiers.__len__() == 0 else None
                    mat = ''
                    if p is not None and me.materials and p.material_index < len(me.materials) and me.materials[p.material_index]:
                        mat = me.materials[p.material_index].name
                    hits.append([round(dd, 2), o.name, round(wn.dot(n), 2), round(wn.z, 2), mat])
                    step = (w - (o.matrix_world @ start)).length + 0.002; travelled += step
                    start = loc + ld * 0.002
                    if travelled > 12: break
            hits.sort(key=lambda h: -h[0]); rays.append({'u': u, 'h': h, 'hits': hits[:12]})
    objs = sorted({h[1] for r in rays for h in r['hits']})
    out[d['id']] = {'door': d, 'rays': rays, 'objects': {nm: chunk_of.get(nm, '?') for nm in objs}}
    first = [r['hits'][0][:3] if r['hits'] else None for r in rays]
    print('P279A', d['id'], 'objects', out[d['id']]['objects'], flush=True)
    print('P279A', d['id'], 'first hits', first, flush=True)
json.dump(out, open(os.environ['OUTJ'], 'w'), indent=1)
print('P279A done', len(out), flush=True)
