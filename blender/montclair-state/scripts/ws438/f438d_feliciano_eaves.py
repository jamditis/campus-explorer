# cm_feliciano_eaves.py (sbx-cemid): replace the stitched Feliciano eave boards with one clean band per roof edge.
# The old object PN_Feliciano_eaves_UNVERIFIED is 11 strips of boards (tile top, fascia, soffit) that follow the
# jagged tier outlines at 153.1 / 156.4 / 161.1 m. This script rebuilds each eave from the tier's own top outline,
# straightened (jogs under JOG m removed, near-collinear runs merged), only along edges where an old eave stood,
# and not where a higher tier's wall rises flush from the edge (the floating bar on the east wall).
# Profile: tile top from the wall line out OVER m at the roof height, a fascia THK m tall, a flat soffit.
import bpy, bmesh, math
from mathutils.bvhtree import BVHTree
from mathutils import Vector

OLD = "PN_Feliciano_eaves_UNVERIFIED"
NEW = "CM_Feliciano_eaves_clean_UNVERIFIED"
TIERS = {153.3: 153.42, 156.6: 156.72, 161.3: 161.42}   # tier object height -> eave top height (old top kept)
JOG, OVER, THK, NEAR = 0.35, 0.50, 0.34, 1.2
SETBACK = 1.5   # a higher tier wall closer than this behind the edge: a wall step, not a roof edge; no eave

old = bpy.data.objects[OLD]
mats = [s.material for s in old.material_slots]
iTILE = next(i for i, m in enumerate(mats) if m and "roof_tile" in m.name)
iFAS = next(i for i, m in enumerate(mats) if m and "fascia" in m.name)
iSOF = next(i for i, m in enumerate(mats) if m and "soffit" in m.name)

# old eave top-face centres, per height band, and the old UV scale (UV units per metre) on tile faces
obm = bmesh.new(); obm.from_mesh(old.data); uvl = obm.loops.layers.uv.active
old_tops = {}; ratios = []
for f in obm.faces:
    if f.normal.z > 0.9:
        c = old.matrix_world @ f.calc_center_median()
        old_tops.setdefault(round(c.z), []).append(c.xy.copy())
        if uvl and f.material_index == iTILE:
            for l in f.loops:
                a, b = l, l.link_loop_next
                d3 = (a.vert.co - b.vert.co).length
                if d3 > 0.3:
                    ratios.append((a[uvl].uv - b[uvl].uv).length / d3)
ratios.sort(); UVS = ratios[len(ratios) // 2] if ratios else 1.0
print("FCMEAVE old faces", len(old.data.polygons), "uv/m", round(UVS, 3), {k: len(v) for k, v in old_tops.items()})

def tier_obj(h):
    return bpy.data.objects[f"PN_Feliciano_tier_{h:.1f}_UNVERIFIED"]

def top_loops(ob, h):
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.transform(ob.matrix_world)
    top = {f for f in bm.faces if f.normal.z > 0.9 and min(v.co.z for v in f.verts) > h - 0.08}
    edges = [e for e in bm.edges if sum(1 for f in e.link_faces if f in top) == 1]
    nxt = {}
    for e in edges:
        f = next(f for f in e.link_faces if f in top)
        for l in f.loops:            # orient along the face winding (CCW seen from above)
            if l.edge == e:
                nxt.setdefault(l.vert.index, []).append(l.link_loop_next.vert.index)
    co = {v.index: v.co.xy.copy() for v in bm.verts}
    loops = []; used = set()
    for s in list(nxt):
        if s in used: continue
        lp = [s]; used.add(s); cur = s
        while True:
            n = [x for x in nxt.get(cur, []) if x not in used or x == s]
            if not n: break
            cur = n[0]
            if cur == s: break
            lp.append(cur); used.add(cur)
        if len(lp) >= 3:
            loops.append([co[i] for i in lp])
    return loops

def inside(p, loops):
    c = False
    for L in loops:
        for i in range(len(L)):
            a, b = L[i], L[i - 1]
            if (a.y > p.y) != (b.y > p.y) and p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x:
                c = not c
    return c

def simplify(L):
    L = [p.copy() for p in L]
    changed = True
    while changed and len(L) > 3:
        changed = False
        best = None
        for i in range(len(L)):
            a, b, c = L[i - 1], L[i], L[(i + 1) % len(L)]
            ab = c - a
            if ab.length < 1e-6:
                d = 0
            else:
                d = abs(ab.x * (b.y - a.y) - ab.y * (b.x - a.x)) / ab.length
            short = min((b - a).length, (c - b).length)
            if d < JOG or (short < JOG * 2 and d < JOG * 2):
                if best is None or d < best[0]:
                    best = (d, i)
        if best:
            L.pop(best[1]); changed = True
    return L

def seg_dist(p, a, b):
    ab = b - a; t = max(0, min(1, (p - a).dot(ab) / max(ab.length_squared, 1e-9)))
    return (a + ab * t - p).length

def line_isect(p1, d1, p2, d2):
    den = d1.x * d2.y - d1.y * d2.x
    if abs(den) < 1e-6: return None
    t = ((p2.x - p1.x) * d2.y - (p2.y - p1.y) * d2.x) / den
    return p1 + d1 * t

def bvh_of(obs):
    bm = bmesh.new()
    for o in obs:
        t = bmesh.new(); t.from_mesh(o.data); t.transform(o.matrix_world)
        tm = bpy.data.meshes.new("_tmp"); t.to_mesh(tm); t.free(); bm.from_mesh(tm); bpy.data.meshes.remove(tm)
    tr = BVHTree.FromBMesh(bm); bm.free(); return tr
HIPS = [o for o in bpy.data.objects if o.name.startswith("PN_Feliciano_hip_roof_")]
ALL = bvh_of([tier_obj(h) for h in TIERS] + HIPS)
def open_outside(q, h):
    # just outside the edge there must be open air: no roof deck right below, nothing above
    p = (q.x, q.y)
    if ALL.ray_cast(Vector((p[0], p[1], h + 0.3)), Vector((0, 0, -1)), 0.9)[0] is not None: return False
    if ALL.ray_cast(Vector((p[0], p[1], h + 0.05)), Vector((0, 0, 1)), 8.0)[0] is not None: return False
    return True

me = bpy.data.meshes.new(NEW); nb = bmesh.new(); nuv = nb.loops.layers.uv.new("UVMap")
hs = sorted(TIERS)
stats = []
for k, h in enumerate(hs):
    zt = TIERS[h]; zb = zt - THK
    HIGH = bvh_of([tier_obj(h2) for h2 in hs[k + 1:]]) if k + 1 < len(hs) else None
    tops = old_tops.get(round(zt - 0.17), []) + old_tops.get(round(zt), []) + old_tops.get(round(zt - 0.5), [])
    for L0 in top_loops(tier_obj(h), h):
        L = simplify(L0)
        # the loops keep the top faces' winding: roof on the left, outside on the right (also for courtyard holes)
        n = len(L)
        keep = []
        for i in range(n):
            a, b = L[i], L[(i + 1) % n]
            d = b - a
            if d.length < 0.05: keep.append(False); continue
            out = Vector((d.y, -d.x)).normalized()
            m = (a + b) / 2
            near_old = sum(1 for t in tops if seg_dist(t, a, b) < NEAR) > 0
            qs = [a + d * t for t in (0.2, 0.5, 0.8)]
            opn = sum(1 for q in qs if open_outside(q + out * 0.6, h)) >= 2
            flush_wall = HIGH is not None and any(
                HIGH.ray_cast(Vector(((m - out * r).x, (m - out * r).y, h + 0.05)), Vector((0, 0, 1)), 8.0)[0] is not None
                for r in (0.3, SETBACK / 2, SETBACK))
            keep.append(near_old and opn and not flush_wall)
        # offset lines, mitred at corners between kept edges
        for i in range(n):
            if not keep[i]: continue
            a, b = L[i], L[(i + 1) % n]
            d = (b - a).normalized(); out = Vector((d.y, -d.x))
            def corner(j, end):
                # outer point at vertex j shared with neighbour edge
                if end == 0:
                    pj = (j - 1) % n; ok = keep[pj]; pa, pb = L[pj], L[j]
                else:
                    pj = (j) % n; ok = keep[(i + 1) % n]; pa, pb = L[(i + 1) % n], L[(i + 2) % n]
                v = L[j % n]
                if ok:
                    dd = (pb - pa).normalized(); oo = Vector((dd.y, -dd.x))
                    x = line_isect(a + out * OVER, d, pa + oo * OVER, dd)
                    if x is not None and (x - v).length < OVER * 3:
                        return x
                return v + out * OVER
            o0 = corner(i, 0); o1 = corner(i + 1, 1)
            i0, i1 = a, b
            vs = [nb.verts.new((p.x, p.y, z)) for p, z in ((i0, zt), (i1, zt), (o1, zt), (o0, zt), (o0, zb), (o1, zb), (i1, zb), (i0, zb))]
            L3 = (b - a).length
            def face(ids, mi, uvs):
                f = nb.faces.new([vs[j] for j in ids]); f.material_index = mi
                for l, uv in zip(f.loops, uvs): l[nuv].uv = (uv[0] * UVS, uv[1] * UVS)
            face([0, 3, 2, 1], iTILE, [(0, 0), (0, OVER), (L3, OVER), (L3, 0)])          # tile top (normal up)
            face([3, 4, 5, 2], iFAS, [(0, THK), (0, 0), (L3, 0), (L3, THK)])             # fascia (outward)
            face([4, 7, 6, 5], iSOF, [(0, OVER), (0, 0), (L3, 0), (L3, OVER)])            # soffit (down)
            stats.append((h, round(L3, 1)))
nb.normal_update()
for f in nb.faces:   # make sure each face points the intended way
    want = {iTILE: Vector((0, 0, 1)), iSOF: Vector((0, 0, -1))}.get(f.material_index)
    if want is not None and f.normal.dot(want) < 0: f.normal_flip()
nb.to_mesh(me); nb.free()
for m in mats: me.materials.append(m)
new = bpy.data.objects.new(NEW, me)
for c in old.users_collection: c.objects.link(new)
# fascia faces must face outward: check against the tier centre
print("FCMEAVE new faces", len(me.polygons), "edges kept", len(stats), "by height", {h: sum(1 for s in stats if s[0] == h) for h in hs})
bpy.data.objects.remove(old, do_unlink=True)
print("FCMEAVE removed", OLD)
