# ws279 probe279b (no save): every rendered mesh with evaluated geometry in a box round each door (u +-1.6 along the face, d -2.5..+2
# across it, + = outside; z sill-0.3..sill+H+0.6). Per object: chunk, modifiers, mesh users, whether its evaluated mesh is closed
# (every edge on two faces), faces in the box, and the faces square to the door (|normal . n| > 0.7) that cross the opening
# rectangle (|u| < 1, sill < z < sill+2.4): depth d, normal sign, material.
import bpy, os, json, math
from bpy.app.handlers import persistent
from mathutils import Vector
DOORS = json.load(open(os.environ['DOORS']))
CH = json.load(open('/workspace/nj-scenes/web/build/main/chunks.json'))
chunk_of = {n: c for c, v in CH.items() for n in v.get('objects', [])}
def near(o, r=8.0):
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
out = {}
for d in DOORS:
    n = Vector((math.sin(math.radians(d['facing'])), math.cos(math.radians(d['facing'])))); t = Vector((-n.y, n.x))
    C = Vector((d['x'], d['y'])); S = d['sill']
    loc = lambda p: ((Vector((p.x, p.y)) - C).dot(t), (Vector((p.x, p.y)) - C).dot(n), p.z)
    recs = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.hide_render or d['id'] not in near(o): continue
        ev = o.evaluated_get(dg); me = ev.to_mesh(); mw = o.matrix_world; nm = mw.to_3x3().inverted().transposed()
        inb = []; sq = []
        for p in me.polygons:
            vs = [loc(mw @ me.vertices[i].co) for i in p.vertices]
            if not any(abs(u) < 1.6 and -2.5 < dd < 2 and S - 0.3 < z < S + 3.0 for u, dd, z in vs): continue
            inb.append(p.index)
            wn = (nm @ p.normal).normalized(); dn = Vector((wn.x, wn.y)).dot(n)
            us = [v[0] for v in vs]; zs = [v[2] for v in vs]
            if abs(dn) > 0.7 and min(us) < 1 and max(us) > -1 and min(zs) < S + 2.4 and max(zs) > S + 0.05:
                mat = me.materials[p.material_index].name if p.material_index < len(me.materials) and me.materials[p.material_index] else ''
                sq.append((round(sum(v[1] for v in vs) / len(vs), 2), 1 if dn > 0 else -1, mat))
        if inb:
            ec = {}
            for p in me.polygons:
                for k in p.edge_keys: ec[k] = ec.get(k, 0) + 1
            closed = all(c == 2 for c in ec.values())
            sqs = sorted(set(sq), key=lambda s: -s[0])
            recs.append({'name': o.name, 'chunk': chunk_of.get(o.name, '?'), 'mods': [m.type for m in o.modifiers],
                         'users': o.data.users, 'closed': closed, 'verts': len(me.vertices), 'in_box': len(inb), 'square': sqs[:10]})
        ev.to_mesh_clear()
    out[d['id']] = recs
    print('P279B', d['id'], 'din', d.get('din'), flush=True)
    for r in recs: print('P279B   ', r['name'][:60], r['chunk'], r['mods'], 'users', r['users'], 'closed', r['closed'], 'inbox', r['in_box'], r['square'][:6], flush=True)
json.dump(out, open(os.environ['OUTJ'], 'w'), indent=1)
print('P279B done', flush=True)
