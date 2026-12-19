# sbx-cesouth S10 (merge208 CHAIN): Susan A. Cole Hall's west portico arcade, the first thing the start view shows.
# 1. Round arches. Each arch of 'Cole Hall west portico arcade (...)' is a row of 24 thin stucco boxes, one per 0.12 m of
#    span, each from its own flat bottom up to the beam, so the soffit reads as a flight of stair steps. The boxes stay;
#    each box's bottom corners move onto the arch's true semicircle (spring and radius fitted to the boxes), so the
#    soffit is one smooth curve with a clean inner face and the front and back faces end on that curve. Same faces.
# 2. The torn pale slab. The portico floor (one stucco box, 128.85 to 130.47 m) reaches 0.3 m past the piers' outer
#    faces; where the plaza falls away north of the third pier its edge stands up as a pale wedge at the pier feet. Its
#    outer face moves back flush with the piers, and the box takes the plaza curb's concrete (COLE_plaza_curb_bs), so
#    what shows of it reads as the portico's step, not a loose slab.
# All UNVERIFIED (arch radius from the model's own boxes; no measured section of the portico).
import bpy, bmesh, math
from mathutils import Vector
TAG = 'FSOUTH10'
o = next((x for x in bpy.data.objects if x.name.startswith('Cole Hall west portico arcade')), None)
if o is None: raise SystemExit(TAG + ' missing Cole Hall west portico arcade')
if o.get('s10_round_arches'): raise SystemExit(TAG + ' already applied')
CURB = bpy.data.materials.get('COLE_plaza_curb_bs')
if CURB is None: raise SystemExit(TAG + ' missing COLE_plaza_curb_bs')
mats = [s.material.name if s.material else '' for s in o.material_slots]
ST = mats.index('COLE_stucco_plain_bq')
mw = o.matrix_world; mwi = mw.inverted()
bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
seen = set(); comps = []
for v in bm.verts:
    if v.index in seen: continue
    st = [v]; c = []; seen.add(v.index)
    while st:
        x = st.pop(); c.append(x)
        for e in x.link_edges:
            y = e.other_vert(x)
            if y.index not in seen: seen.add(y.index); st.append(y)
    comps.append(c)
W = lambda v: mw @ v.co
def frame(c):
    # a box's horizontal axes: thin axis t (shortest horizontal edge), its length, the long one
    es = {e for v in c for e in v.link_edges}
    hz = [(W(e.verts[1]) - W(e.verts[0])) for e in es]
    hz = [Vector((d.x, d.y, 0)) for d in hz if abs(d.z) < 1e-4 and d.length > 1e-4]
    if len(hz) < 2: return None
    hz.sort(key=lambda d: d.length)
    return hz[0].normalized(), hz[0].length, hz[-1].length
slices = []; floor = None
for c in comps:
    if len(c) != 8: continue
    if any(f.material_index != ST for v in c for f in v.link_faces): continue
    zs = [W(v).z for v in c]; fr = frame(c)
    if fr is None: continue
    t, thin, deep = fr
    if thin < 0.2 and deep > 0.3 and max(zs) - min(zs) < 3.0 and min(zs) > 131.0:
        m = sum((W(v) for v in c), Vector()) / 8
        slices.append(dict(c=c, t=t, m=m, w=thin, zb=min(zs)))
    if deep > 15 and min(zs) < 129.6 and 130.3 < max(zs) < 130.7:
        floor = c
# chains of slices: same thin axis, on one line, touching
for s in slices:
    if s['t'].x < -1e-6 or (abs(s['t'].x) < 1e-6 and s['t'].y < 0): s['t'] = -s['t']
used = set(); chains = []
for i, s in enumerate(slices):
    if i in used: continue
    n = Vector((-s['t'].y, s['t'].x, 0))
    line = [j for j, q in enumerate(slices) if j not in used and abs(q['t'].dot(s['t'])) > 0.999 and abs((q['m'] - s['m']).dot(n)) < 0.05]
    line.sort(key=lambda j: slices[j]['m'].dot(s['t']))
    cur = []
    for j in line:
        if cur and slices[j]['m'].dot(s['t']) - slices[cur[-1]]['m'].dot(s['t']) > slices[j]['w'] + 0.05:
            chains.append(cur); cur = []
        cur.append(j)
    if cur: chains.append(cur)
    used.update(line)
narch = 0; nmove = 0
for ch in chains:
    if len(ch) < 6: continue
    t = slices[ch[0]]['t']
    us = [W(v).dot(t) for j in ch for v in slices[j]['c']]
    u0, u1 = min(us), max(us); uc = (u0 + u1) / 2; R = (u1 - u0) / 2
    zs_fit = [slices[j]['zb'] - math.sqrt(max(0.0, R * R - (slices[j]['m'].dot(t) - uc) ** 2)) for j in ch]
    zs_fit.sort(); zspring = zs_fit[len(zs_fit) // 2]
    for j in ch:
        c = slices[j]['c']; zb = slices[j]['zb']
        for v in c:
            p = W(v)
            if p.z > zb + 0.01: continue
            z = zspring + math.sqrt(max(0.0, R * R - (p.dot(t) - uc) ** 2))
            v.co = mwi @ Vector((p.x, p.y, z)); nmove += 1
    narch += 1
# portico floor: outer face flush with the piers, concrete
fl_note = 'none'
if floor is not None:
    piers = [c for c in comps if len(c) == 8 and abs(min(W(v).z for v in c) - 130.47) < 0.05 and max(W(v).z for v in c) > 134.0
             and (frame(c) or (0, 0, 0))[1] > 0.4]
    t, thin, deep = frame(floor)            # thin axis = across the portico
    walls = next((x for x in bpy.data.objects if x.name.startswith('Susan A. Cole Hall walls')), None)
    fm = sum((W(v) for v in floor), Vector()) / 8
    if walls is not None:
        wc = sum((walls.matrix_world @ v.co for v in walls.data.vertices), Vector()) / len(walls.data.vertices)
        if t.dot(Vector((fm.x - wc.x, fm.y - wc.y, 0))) < 0: t = -t       # t points away from the building
    if piers:
        front = max(W(v).dot(t) for c in piers for v in c)
        out = [v for v in floor if W(v).dot(t) > front + 0.01]
        for v in out:
            p = W(v); p = p - t * (p.dot(t) - front); v.co = mwi @ p
        fl_note = f'outer face moved {len(out)} verts to the pier front'
    if CURB.name not in mats:
        o.data.materials.append(CURB); mats.append(CURB.name)
    ci = mats.index(CURB.name)
    for f in {f for v in floor for f in v.link_faces}: f.material_index = ci
bm.to_mesh(o.data); bm.free(); o.data.update()
o['s10_round_arches'] = f'{narch} arches rounded'
print(TAG, 'slices', len(slices), 'arches rounded', narch, 'verts moved', nmove, 'floor:', fl_note, flush=True)
