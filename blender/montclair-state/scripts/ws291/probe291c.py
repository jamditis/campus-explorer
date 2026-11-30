# ws291 probe291c (no save): the evaluated ground (modifiers on: the terrain's height comes from its node stack) on a grid
# in each door's frame, for f291a, which runs with modifiers off. Highest hit on rendered meshes but trees and the CELS
# building. Writes GOUT = {door: {u0, du, nu, d0, dd, nd, z: [[...] per u]}}.
import bpy, os, json, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
S = 137.40
G = {'cels1': dict(x=77.35, y=189.20, f=292.0, u0=-2.0, nu=41, du=0.1, d0=0.0, nd=101, dd=0.1),
     'cels2': dict(x=106.86, y=150.62, f=203.0, u0=-2.5, nu=126, du=0.1, d0=0.0, nd=61, dd=0.05)}
dg = bpy.context.evaluated_depsgraph_get(); out = {}
for k, g in G.items():
    n = Vector((math.sin(math.radians(g['f'])), math.cos(math.radians(g['f'])), 0)); t = Vector((-n.y, n.x, 0)); C = Vector((g['x'], g['y'], 0))
    objs = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.hide_render or o.name.startswith(('T_', 'CELS')): continue
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        if not (min(p.x for p in bb) - 15 < C.x < max(p.x for p in bb) + 15 and min(p.y for p in bb) - 15 < C.y < max(p.y for p in bb) + 15): continue
        if min(p.z for p in bb) > S + 3 or max(p.z for p in bb) < S - 6: continue
        try: objs.append((o, BVHTree.FromObject(o, dg), o.matrix_world.inverted()))
        except ValueError: pass
    Z = []
    for i in range(g['nu']):
        row = []
        for j in range(g['nd']):
            p = C + t * (g['u0'] + i * g['du']) + n * (g['d0'] + j * g['dd']); p.z = S + 3; best = None
            for o, tr, mi in objs:
                lo = mi @ p; ld = mi.to_3x3() @ Vector((0, 0, -1)); s = ld.length; ld.normalize()
                h = tr.ray_cast(lo, ld, 12 * s)
                if h[0] is not None:
                    z = (o.matrix_world @ h[0]).z
                    if best is None or z > best: best = z
            row.append(None if best is None else round(best, 3))
        Z.append(row)
    out[k] = dict(g, z=Z)
    print('P291C', k, 'objects', len(objs), 'none', sum(r.count(None) for r in Z), flush=True)
json.dump(out, open(os.environ['GOUT'], 'w'))
print('P291C written', os.environ['GOUT'], flush=True)
