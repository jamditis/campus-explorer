# ws279 probe279c (no save): plan sections round each door at sill+0.3, sill+1.2 and sill+2.2 (evaluated meshes, rendered objects
# only, 6 m round the door). Writes the cut segments per object, in the door frame (u along the face, d outward), and each
# object's modifiers with their node groups and base/evaluated vertex counts.
import bpy, os, json, math
from bpy.app.handlers import persistent
from mathutils import Vector
DOORS = json.load(open(os.environ['DOORS']))
R = 6.0
def near(o, r=R):
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = [min(v[i] for v in bb) for i in range(3)]; hi = [max(v[i] for v in bb) for i in range(3)]
    if hi[0] - lo[0] > 400 or hi[1] - lo[1] > 400: return []
    return [d['id'] for d in DOORS if lo[0] - r <= d['x'] <= hi[0] + r and lo[1] - r <= d['y'] <= hi[1] + r
            and lo[2] - 3 <= d['sill'] <= hi[2] + 1]
@persistent
def _off(*a):
    for o in bpy.data.objects:
        if not near(o, 10):
            for m in o.modifiers: m.show_viewport = False
bpy.app.handlers.load_post.append(_off)
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
dg = bpy.context.evaluated_depsgraph_get()
out = {}
for d in DOORS:
    n = Vector((math.sin(math.radians(d['facing'])), math.cos(math.radians(d['facing'])))); t = Vector((-n.y, n.x))
    C = Vector((d['x'], d['y'])); S = d['sill']
    loc = lambda p: [round((Vector((p.x, p.y)) - C).dot(t), 3), round((Vector((p.x, p.y)) - C).dot(n), 3)]
    rec = {}
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.hide_render or d['id'] not in near(o): continue
        ev = o.evaluated_get(dg); me = ev.to_mesh(); mw = o.matrix_world
        W = [mw @ v.co for v in me.vertices]
        segs = {}
        for h in (0.3, 1.2, 2.2):
            z = S + h; ss = []
            for p in me.polygons:
                vs = [W[i] for i in p.vertices]
                if min(v.z for v in vs) > z or max(v.z for v in vs) < z: continue
                pts = []
                for i in range(len(vs)):
                    a, b = vs[i], vs[(i + 1) % len(vs)]
                    if (a.z - z) * (b.z - z) < 0 or (a.z == z and b.z != z):
                        f = (z - a.z) / (b.z - a.z) if b.z != a.z else 0; pts.append(a.lerp(b, f))
                if len(pts) >= 2:
                    pa, pb = loc(pts[0]), loc(pts[1])
                    if max(abs(pa[0]), abs(pb[0])) < R + 4 and max(abs(pa[1]), abs(pb[1])) < R + 4: ss.append([pa, pb])
            if ss: segs[str(h)] = ss
        if segs:
            rec[o.name] = {'segs': segs, 'mods': [[m.type, m.node_group.name if m.type == 'NODES' and m.node_group else ''] for m in o.modifiers],
                           'base_v': len(o.data.vertices), 'eval_v': len(me.vertices)}
        ev.to_mesh_clear()
    out[d['id']] = rec
    print('P279C', d['id'], {k: (v['base_v'], v['eval_v'], v['mods']) for k, v in rec.items() if v['mods']}, flush=True)
json.dump(out, open(os.environ['OUTJ'], 'w'))
print('P279C done', flush=True)
