# cm_dickson_stepwall.py (sbx-cemid): the wall where Dickson's tall wing rises above the low east roof is a zigzag
# of LiDAR triangles (145.26 -> 152.51 m) in "Dickson Hall roof (LiDAR)". Facing different ways, they catch the
# sun as tan spikes. Replace each connected run with one flat brick quad through the run's top edge line.
import bpy, bmesh
from mathutils import Vector

OB = "Dickson Hall roof (LiDAR)"
ob = bpy.data.objects[OB]
mw = ob.matrix_world; inv = mw.inverted()
bm = bmesh.new(); bm.from_mesh(ob.data); bm.faces.ensure_lookup_table()
mat_i = next(i for i, s in enumerate(ob.material_slots) if s.material and s.material.name.startswith("QB_Dickson_brick"))

def is_step(f):
    if len(f.verts) != 3 or abs(f.normal.z) > 0.3: return False
    zs = sorted((mw @ v.co).z for v in f.verts)
    return zs[0] < 145.6 and zs[2] > 152.2
sel = {f for f in bm.faces if is_step(f)}
runs = []; seen = set()
for f in sel:
    if f in seen: continue
    st = [f]; seen.add(f); r = []
    while st:
        g = st.pop(); r.append(g)
        for e in g.edges:
            for h in e.link_faces:
                if h in sel and h not in seen: seen.add(h); st.append(h)
    runs.append(r)
new = []
for r in runs:
    tops = []; bots = []
    for f in r:
        for v in f.verts:
            w = mw @ v.co
            (tops if w.z > 152 else bots).append(w)
    pts = tops + bots
    c = sum((p.xy for p in pts), Vector((0, 0))) / len(pts)
    # principal direction in plan
    sxx = sum((p.x - c.x) ** 2 for p in pts); syy = sum((p.y - c.y) ** 2 for p in pts); sxy = sum((p.x - c.x) * (p.y - c.y) for p in pts)
    import math
    ang = 0.5 * math.atan2(2 * sxy, sxx - syy); d = Vector((math.cos(ang), math.sin(ang)))
    ts = [(p.xy - c).dot(d) for p in pts]
    # line through the top vertices (they line up with the parapet above)
    n = Vector((-d.y, d.x)); off = sum((p.xy - c).dot(n) for p in tops) / max(len(tops), 1)
    a = c + d * min(ts) + n * off; b = c + d * max(ts) + n * off
    zb = min(p.z for p in pts); zt = max(p.z for p in pts)
    # face toward where the old triangles faced (the low roof side)
    avg_n = sum(((mw.to_3x3() @ f.normal).xy for f in r), Vector((0, 0)))
    quad = [Vector((a.x, a.y, zb)), Vector((b.x, b.y, zb)), Vector((b.x, b.y, zt)), Vector((a.x, a.y, zt))]
    new.append((quad, avg_n, len(r), round((b - a).length, 1)))
uvl = bm.loops.layers.uv.active
ratios = []
for f in sel:
    for l in f.loops:
        d3 = (l.vert.co - l.link_loop_next.vert.co).length
        if uvl and d3 > 1: ratios.append((l[uvl].uv - l.link_loop_next[uvl].uv).length / d3)
ratios.sort(); S = ratios[len(ratios) // 2] if ratios else 1.0
print("FCMDKSTEP uv per metre", round(S, 3))
bmesh.ops.delete(bm, geom=list(sel), context="FACES")
for quad, avg_n, k, L in new:
    vs = [bm.verts.new(inv @ q) for q in quad]
    f = bm.faces.new(vs); f.material_index = mat_i; f.normal_update()
    if uvl:
        for l in f.loops:
            w = mw @ l.vert.co
            l[uvl].uv = (((w.xy - quad[0].xy).length) * S, (w.z - quad[0].z) * S)
    if (mw.to_3x3() @ f.normal).xy.dot(avg_n) < 0: f.normal_flip()
    print("FCMDKSTEP run", k, "tris ->1 quad, length", L)
bm.to_mesh(ob.data); bm.free(); ob.data.update()
print("FCMDKSTEP removed", len(sel), "triangles, added", len(new), "quads; faces now", len(ob.data.polygons))
