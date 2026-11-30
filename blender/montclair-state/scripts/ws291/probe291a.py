# ws291 probe291a (no save): ground grid in front of a door. PTS = JSON list of {id, x, y, sill, facing}. Rays down from
# sill + 3 m at d = 0.25..OUT m out (step 0.5) and u = -3..3 (step 1); first (highest) hit on rendered meshes but trees.
# Prints height minus sill and the hit object per row.
import bpy, os, json, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
PTS = json.loads(os.environ['PTS']); OUTD = float(os.environ.get('OUT', '6'))
dg = bpy.context.evaluated_depsgraph_get()
for d in PTS:
    n = Vector((math.sin(math.radians(d['facing'])), math.cos(math.radians(d['facing'])), 0)); t = Vector((-n.y, n.x, 0))
    C = Vector((d['x'], d['y'], 0)); S = d['sill']; objs = []
    R = OUTD + 4
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.hide_render or o.name.startswith('T_'): continue
        bb = [o.matrix_world @ Vector(k) for k in o.bound_box]
        if not (min(p.x for p in bb) - R < C.x < max(p.x for p in bb) + R and min(p.y for p in bb) - R < C.y < max(p.y for p in bb) + R): continue
        if min(p.z for p in bb) > S + 3 or max(p.z for p in bb) < S - 6: continue
        try: objs.append((o, BVHTree.FromObject(o, dg)))
        except ValueError: pass
    names = {}
    dd = 0.25
    while dd <= OUTD + 1e-6:
        row = []
        for u in range(int(os.environ.get("U0", "-3")), int(os.environ.get("U1", "3")) + 1):
            org = C + n * dd + t * u; org.z = S + 3.0; best = None
            for o, tr in objs:
                mi = o.matrix_world.inverted(); lo = mi @ org; ld = mi.to_3x3() @ Vector((0, 0, -1)); s = ld.length; ld.normalize()
                hit = tr.ray_cast(lo, ld, 12 * s)
                if hit[0] is not None:
                    z = (o.matrix_world @ hit[0]).z
                    if best is None or z > best[0]: best = (z, o.name)
            if best is None: row.append('   none'); continue
            k = names.setdefault(best[1], chr(65 + len(names)))
            row.append('%+.2f%s' % (best[0] - S, k))
        print('P291A', d['id'], 'd=%.2f' % dd, ' '.join(row), flush=True)
        dd += 0.5
    print('P291A', d['id'], 'objects', {v: k for k, v in names.items()}, flush=True)
