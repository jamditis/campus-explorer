# ws303 f303a = ws279 f279a with the half width W2 from the environment (default 1.0, as f279a). (merge208 CHAIN, base meshes, modifiers off): doorways for the rough interiors, after ofj-ceinteriors' door list
# (officejawn, ofj-ceinteriors data/door-list.md, Nov 28: centre on the published shell's outer face, sill = the plan's floor,
# 2.0 x 2.4 m, facing = outward normal). DOORS = JSON list of {id, x, y, sill, facing, din}; IDS = comma list of the ids to cut.
# din = the plan's lining inner face, metres inside the centre (plan outline + wall + LINING 0.15, blender/scripted/rough.py).
#
# Per door, in the door frame (u along the face, d outward, z):
# - Facade objects: rendered meshes with a face square to the door (|n . facing| > 0.7) across the opening (|u| < 1,
#   sill < z < sill + 2.4) at -1.5 < d < 2. DOUT = their outermost such face + 0.05; DIN = the lining, or past the innermost
#   such face when the main model's wall stands deeper than the lining.
# - Each facade object is bisected on the box planes (u = +-1, z = sill and sill + 2.4, d = DOUT and -DIN) and every face whose
#   centre lies in the box above the sill goes. Faces at the sill (paving, thresholds) stay. Vertices outside the box keep
#   their places (checked).
# - Threshold: a Paving_concrete quad 1 cm over the sill from DOUT to -DIN (the terrain runs on under the facade).
# - Jambs and head: quads from the facade's front face at that edge to -DIN, so the opening reads as a wall's depth and closes
#   the gap to the plan's lining. They join the front object (the one with the outermost face at the door's middle), so they
#   export in its tile, with the material most of its removed faces carried, mapped 1 m = 1 UV unit.
import bpy, bmesh, math, os, json, re
from mathutils import Vector, kdtree
TAG = 'F279A'; OB = bpy.data.objects
W2 = float(os.environ.get('W2', '1.0')); H = 2.4; EPS = 0.01  # ws303: W2 (half width) from the environment
TALL = 1.0  # a wall face reaches at least this far above the sill
VERT = 0.5  # objects with only low faces across the opening: below this share of vertical face area near the door, ground
DL = json.load(open(os.environ['DOORS'])); IDS = os.environ['IDS'].split(',')
DOORS = [d for d in DL if d['id'] in IDS]
assert len(DOORS) == len(IDS), (IDS, [d['id'] for d in DL])
SKIP_PREFIX = tuple(os.environ.get('SKIP_PREFIX', 'T_').split(','))  # trees
def mat_name(me, i):
    return me.materials[i].name if i < len(me.materials) and me.materials[i] else ''
for D in DOORS:
    n = Vector((math.sin(math.radians(D['facing'])), math.cos(math.radians(D['facing'])), 0.0)); t = Vector((-n.y, n.x, 0.0))
    C = Vector((D['x'], D['y'], 0.0)); SILL = D['sill']
    loc = lambda p: ((p - C).dot(t), (p - C).dot(n), p.z)
    cands = []
    for o in OB:
        if o.type != 'MESH' or o.hide_render or o.name.startswith(SKIP_PREFIX): continue
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        if max(v.z for v in bb) < SILL + 0.05 or min(v.z for v in bb) > SILL + H: continue
        L = [loc(v) for v in bb]
        if max(l[0] for l in L) < -W2 - 3 or min(l[0] for l in L) > W2 + 3 or max(l[1] for l in L) < -3 or min(l[1] for l in L) > 3:
            # a long face's bbox can miss in corner frames; test the axis-aligned box too
            if not (min(v.x for v in bb) - 3 < C.x < max(v.x for v in bb) + 3 and min(v.y for v in bb) - 3 < C.y < max(v.y for v in bb) + 3):
                continue
        cands.append(o)
    # square faces across the opening, per object (world)
    sq = {}
    for o in cands:
        mw = o.matrix_world; nm = mw.to_3x3().inverted().transposed(); me = o.data
        for p in me.polygons:
            wn = (nm @ p.normal); wn.z = 0
            if wn.length < 1e-6: continue
            wn.normalize(); dn = wn.dot(n)
            if abs(dn) < 0.7: continue
            L = [loc(mw @ me.vertices[i].co) for i in p.vertices]
            us = [l[0] for l in L]; zs = [l[2] for l in L]; dc = sum(l[1] for l in L) / len(L)
            if min(us) >= W2 or max(us) <= -W2 or min(zs) >= SILL + H or max(zs) <= SILL + 0.05 or not -1.5 < dc < 2: continue
            low = max(zs) < SILL + TALL  # a base course or curb: cut with its wall, but it does not set the box
            sq.setdefault(o.name, []).append((dc, min(us), max(us), min(zs), max(zs), mat_name(me, p.material_index), low))
    def vertical_share(o):
        mw = o.matrix_world; nm = mw.to_3x3().inverted().transposed(); me = o.data; va = ta = 0.0
        for p in me.polygons:
            L = [loc(mw @ me.vertices[i].co) for i in p.vertices]
            if max(abs(l[0]) for l in L) > W2 + 2 or max(abs(l[1]) for l in L) > 3: continue
            a = p.area; wn = (nm @ p.normal).normalized(); ta += a; va += a if abs(wn.z) < 0.5 else 0.0
        return va / ta if ta else 0.0
    for k in list(sq):
        if any(not f[6] for f in sq[k]): continue  # a wall face across the opening: a facade object, whatever else it holds
        vs = vertical_share(OB[k])
        if vs < VERT: print(TAG, D['id'], 'ground, not cut:', k[:60], 'vertical share %.2f' % vs, flush=True); del sq[k]
    tall = {k: v for k, v in sq.items() if any(not f[6] for f in v)}
    if not tall:
        raise SystemExit(f'{TAG} refused: {D["id"]} has no wall face across the opening')
    alld = [f[0] for v in tall.values() for f in v if not f[6]]
    # every face of the cut objects reaches DOUT (a sill ledge or base course stands proud of the wall); walls set DIN
    DOUT = min(max(f[0] for v in sq.values() for f in v) + 0.05, 1.5); DIN = max(D['din'], -min(alld) + 0.05)
    def front_at(u, z):
        best = None
        for nm_, fs in sq.items():
            for f in fs:
                if f[6]: continue
                if f[1] - EPS <= u <= f[2] + EPS and f[3] - EPS <= z <= f[4] + EPS and (best is None or f[0] > best[0]): best = (f[0], nm_)
        return best
    fl = front_at(-W2 + 0.02, SILL + 1.2); fr = front_at(W2 - 0.02, SILL + 1.2); fh = front_at(0.0, SILL + H - 0.02); fm = front_at(0.0, SILL + 1.2)
    print(TAG, D['id'], 'facade objects', {k[:50]: len(v) for k, v in sq.items()}, 'DOUT %.2f DIN %.2f' % (DOUT, DIN),
          'front L/R/head/mid', [None if f is None else round(f[0], 2) for f in (fl, fr, fh, fm)], flush=True)
    inbox = lambda u, d, z, e=0.0: -W2 - e <= u <= W2 + e and -DIN - e <= d <= DOUT + e and SILL - e <= z <= SILL + H + e
    planes = [(C + t * W2, t), (C - t * W2, t), (Vector((0, 0, SILL)), Vector((0, 0, 1))), (Vector((0, 0, SILL + H)), Vector((0, 0, 1))),
              (C + n * DOUT, n), (C - n * DIN, n)]
    removed_mats = {}; front_obj = OB[max(tall.items(), key=lambda kv: max(f[0] for f in kv[1] if not f[6]))[0]]
    for nm_ in sq:
        o = OB[nm_]; mw = o.matrix_world; me = o.data
        if me.users > 1:  # a shared mesh: give this object its own copy, so other users keep theirs
            o.data = me.copy(); me = o.data
        before = [(mw @ v.co).freeze() for v in me.vertices if not inbox(*loc(mw @ v.co), e=EPS)]
        bm = bmesh.new(); bm.from_mesh(me); bm.transform(mw)
        def touching():
            fs = []
            for f in bm.faces:
                L = [loc(v.co) for v in f.verts]
                if max(l[0] for l in L) < -W2 - EPS or min(l[0] for l in L) > W2 + EPS: continue
                if max(l[1] for l in L) < -DIN - EPS or min(l[1] for l in L) > DOUT + EPS: continue
                if max(l[2] for l in L) < SILL - EPS or min(l[2] for l in L) > SILL + H + EPS: continue
                fs.append(f)
            return fs
        for co, no in planes:
            fs = touching()
            if not fs: break
            es = list({e for f in fs for e in f.edges}); vs = list({v for f in fs for v in f.verts})
            bmesh.ops.bisect_plane(bm, geom=fs + es + vs, plane_co=co, plane_no=no, dist=0.0005)
        gone = []; left = 0
        for f in touching():
            c = f.calc_center_median(); u, d, z = loc(c)
            if -W2 + 0.001 < u < W2 - 0.001 and -DIN + 0.001 < d < DOUT - 0.001 and SILL + 0.03 < z < SILL + H - 0.001:
                # only faces wholly in the box go; a face the bisect could not split (a concave n-gon) stays and is counted
                if not all(inbox(*loc(v.co), e=0.002) for v in f.verts): left += 1; continue
                gone.append(f); mn = mat_name(me, f.material_index)
                wn = f.normal.copy(); wn.z = 0
                if wn.length > 1e-6 and abs(wn.normalized().dot(n)) > 0.7: removed_mats[(nm_, mn)] = removed_mats.get((nm_, mn), 0) + f.calc_area()
        area = sum(f.calc_area() for f in gone)
        bmesh.ops.delete(bm, geom=gone, context='FACES_ONLY')
        bmesh.ops.delete(bm, geom=[e for e in bm.edges if not e.link_faces and all(inbox(*loc(v.co), e=EPS) for v in e.verts)], context='EDGES')
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_edges and inbox(*loc(v.co), e=EPS)], context='VERTS')
        bm.transform(mw.inverted()); bm.to_mesh(me); bm.free(); me.update()
        after = [(mw @ v.co).freeze() for v in me.vertices if not inbox(*loc(mw @ v.co), e=EPS)]
        # bisecting moves no vertex; it adds new ones on the planes (some outside the box, where a plane crosses a large face)
        kd = kdtree.KDTree(len(after))
        for i, c in enumerate(after): kd.insert(c, i)
        kd.balance()
        miss = [c for c in before if kd.find(c)[2] > 0.001]  # 1 mm: the world/local round trip moves nothing more
        ok = not miss
        if miss: print(TAG, D['id'], 'missing outside verts', len(miss), miss[:3], flush=True)
        print(TAG, D['id'], 'cut', nm_[:60], 'faces removed', len(gone), 'area %.2f' % area, 'left (not split)', left, 'outside verts kept', ok,
              'outside verts before/after', len(before), len(after), flush=True)
        if not ok:
            raise SystemExit(f'{TAG} refused: {D["id"]} {nm_} moved vertices outside the box')
    # reveals on the front object
    # the wall: the object and material that lost the most square face area in the opening (not the glass in front of it)
    # glazing, frames and mullions are not a wall's depth
    wallish = {k: a for k, a in removed_mats.items() if not re.search(r'(?i)glass|glaz|mullion|frame', k[1])} or removed_mats
    byobj = {}
    for (o_, m), a in wallish.items(): byobj[o_] = byobj.get(o_, 0) + a
    fo = OB[max(byobj, key=byobj.get)] if byobj else front_obj; me = fo.data; mw = fo.matrix_world
    own = {m: a for (o_, m), a in wallish.items() if o_ == fo.name}
    mat = max(own, key=own.get)
    mi = [mat_name(me, i) for i in range(len(me.materials))]
    if mat not in mi:
        me.materials.append(bpy.data.materials.get(mat)); mi.append(mat)
    MI = mi.index(mat)
    P = lambda u, d, z: mw.inverted() @ (C + t * u + n * d + Vector((0, 0, z)))
    quads = []
    if fl and fl[0] > -DIN: quads.append(('jambL', [(-W2, fl[0], SILL), (-W2, -DIN, SILL), (-W2, -DIN, SILL + H), (-W2, fl[0], SILL + H)]))
    if fr and fr[0] > -DIN: quads.append(('jambR', [(W2, fr[0], SILL), (W2, fr[0], SILL + H), (W2, -DIN, SILL + H), (W2, -DIN, SILL)]))
    if fh and fh[0] > -DIN: quads.append(('head', [(-W2, fh[0], SILL + H), (-W2, -DIN, SILL + H), (W2, -DIN, SILL + H), (W2, fh[0], SILL + H)]))
    # threshold: the terrain runs on under the facade, so without it a strip of lawn shows between the wall and the plan's floor
    TH = os.environ.get('THRESHOLD', 'Paving_concrete')
    if TH not in mi:
        me.materials.append(bpy.data.materials.get(TH)); mi.append(TH)
    TI = mi.index(TH); ZT = SILL + 0.01
    quads.append(('sill', [(-W2, DOUT, ZT), (W2, DOUT, ZT), (W2, -DIN, ZT), (-W2, -DIN, ZT)]))
    bm = bmesh.new(); bm.from_mesh(me); uvl = bm.loops.layers.uv.active or bm.loops.layers.uv.new()
    for name, q in quads:
        f = bm.faces.new([bm.verts.new(P(*p)) for p in q]); f.material_index = TI if name == 'sill' else MI; f.smooth = False
        f.normal_update(); wn = (mw.to_3x3().inverted().transposed() @ f.normal).normalized()
        want = t if name == 'jambL' else -t if name == 'jambR' else Vector((0, 0, 1)) if name == 'sill' else Vector((0, 0, -1))  # into the opening
        if wn.dot(want) < 0: f.normal_flip()
        for l in f.loops:
            u, d, z = loc(mw @ l.vert.co)
            l[uvl].uv = (d, z) if name.startswith('jamb') else (u, d)
    bm.to_mesh(me); bm.free(); me.update()
    print(TAG, D['id'], 'reveals', [q[0] for q in quads], 'on', fo.name[:60], 'material', mat, 'removed square faces by material',
          {k[1]: round(v, 2) for k, v in removed_mats.items()}, flush=True)
    D['DOUT'] = DOUT; D['DIN'] = DIN
print(TAG, 'DONE', json.dumps([{k: d[k] for k in ('id', 'DOUT', 'DIN')} for d in DOORS]), flush=True)
