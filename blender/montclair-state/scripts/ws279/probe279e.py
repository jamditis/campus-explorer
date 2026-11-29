# ws279 probe279e (no save, modifiers off): faces of the objects named in OBJS (substring) within 8 m of the door DOOR, by
# material: u range along the face, d range, z range (door frame: u along, d outward). Finds a storefront's glass.
import bpy, os, json, math
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
d = [x for x in json.load(open(os.environ['DOORS'])) if x['id'] == os.environ['DOOR']][0]
n = Vector((math.sin(math.radians(d['facing'])), math.cos(math.radians(d['facing'])), 0)); t = Vector((-n.y, n.x, 0)); C = Vector((d['x'], d['y'], 0))
for o in bpy.data.objects:
    if o.type != 'MESH' or not any(s in o.name for s in os.environ['OBJS'].split('|')): continue
    mw = o.matrix_world; me = o.data; agg = {}
    for p in me.polygons:
        L = [((mw @ me.vertices[i].co) - C) for i in p.vertices]
        us = [l.dot(t) for l in L]; ds = [l.dot(n) for l in L]; zs = [(mw @ me.vertices[i].co).z for i in p.vertices]
        if min(us) > 8 or max(us) < -8 or min(ds) > 3 or max(ds) < -3: continue
        m = me.materials[p.material_index].name if p.material_index < len(me.materials) and me.materials[p.material_index] else ''
        a = agg.setdefault(m, [9e9, -9e9, 9e9, -9e9, 9e9, -9e9, 0])
        a[0] = min(a[0], min(us)); a[1] = max(a[1], max(us)); a[2] = min(a[2], min(ds)); a[3] = max(a[3], max(ds)); a[4] = min(a[4], min(zs)); a[5] = max(a[5], max(zs)); a[6] += 1
    if os.environ.get('GLASS'):  # one line per glass face: its u range (window bays)
        for p in me.polygons:
            m = me.materials[p.material_index].name if p.material_index < len(me.materials) and me.materials[p.material_index] else ''
            if 'glass' not in m.lower(): continue
            L = [((mw @ me.vertices[i].co) - C) for i in p.vertices]; us = [l.dot(t) for l in L]; zs = [(mw @ me.vertices[i].co).z for i in p.vertices]
            if -8 < min(us) < 8 and abs(sum(l.dot(n) for l in L) / len(L)) < 1: print('P279E glass u %.2f..%.2f z %.2f..%.2f' % (min(us), max(us), min(zs), max(zs)), flush=True)
    for m, a in agg.items(): print('P279E', o.name[:40], m[:40], 'u %.2f..%.2f d %.2f..%.2f z %.2f..%.2f n %d' % tuple(a), flush=True)
