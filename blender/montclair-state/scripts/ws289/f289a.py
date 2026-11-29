# ws289 f289a (merge208 CHAIN, base meshes): Feliciano's doorways step up to the plan's raised floors. The coordinator moved
# the plan floors to the measured ground at the doors (Nov 29: ground + 0.02; the LiDAR and walk surfaces are measured, the
# floors were UNVERIFIED): Feliciano L2 138.80 -> 139.00 (door 1), L1 134.00 -> 134.16 (doors 2 and 3). ws279 cut the
# openings from the old floors; each opening's bottom is filled up to the new sill with a block in the opening (top in
# Paving_concrete, faces in the wall's stucco), joined to the object that carries its reveals. The head stays where it was,
# so the clear height is 2.4 - the raise (2.20 and 2.24 m).
import bpy, bmesh, math, json, os
from mathutils import Vector
TAG = 'F289A'; OB = bpy.data.objects
NEW = {'feliciano1': 139.00, 'feliciano2': 134.16, 'feliciano3': 134.16}
DL = {d['id']: d for d in json.load(open(os.environ['DOORS']))}
W2 = 1.0
for did, sill in NEW.items():
    d = DL[did]; old = d.get('plan_floor_before', d['sill'])  # the floor the opening was cut from
    n = Vector((math.sin(math.radians(d['facing'])), math.cos(math.radians(d['facing'])), 0)); t = Vector((-n.y, n.x, 0))
    C = Vector((d['x'], d['y'], 0)); DOUT = d['DOUT']; DIN = d['DIN']
    o = OB['Feliciano School of Business walls']; me = o.data; mw = o.matrix_world; inv = mw.inverted()
    names = [m.name if m else '' for m in me.materials]
    def mi(nm):
        if nm not in names: me.materials.append(bpy.data.materials[nm]); names.append(nm)
        return names.index(nm)
    TOP = mi('Paving_concrete'); SIDE = mi('PG_Feliciano_wall_stucco_plain_no_shader_windows_UNVERIFIED')
    P = lambda u, dd, z: inv @ (C + t * u + n * dd + Vector((0, 0, z)))
    bm = bmesh.new(); bm.from_mesh(me); uvl = bm.loops.layers.uv.active or bm.loops.layers.uv.new()
    def quad(pts, m, want):
        f = bm.faces.new([bm.verts.new(P(*p)) for p in pts]); f.material_index = m; f.normal_update()
        if (mw.to_3x3() @ f.normal).dot(want) < 0: f.normal_flip()
        for l in f.loops:
            w = mw @ l.vert.co; q = w - C; l[uvl].uv = (q.dot(t), w.z if abs(f.normal.z) < 0.5 else q.dot(n))
    z0, z1 = old, sill
    quad([(-W2, DOUT, z1), (W2, DOUT, z1), (W2, -DIN, z1), (-W2, -DIN, z1)], TOP, Vector((0, 0, 1)))
    quad([(-W2, DOUT, z0), (W2, DOUT, z0), (W2, DOUT, z1), (-W2, DOUT, z1)], SIDE, n)          # riser, outside
    quad([(-W2, -DIN, z0), (W2, -DIN, z0), (W2, -DIN, z1), (-W2, -DIN, z1)], SIDE, -n)         # riser, inside (behind the lining)
    bm.to_mesh(me); bm.free(); me.update()
    print(TAG, did, 'sill', old, '->', sill, 'block', round(z1 - z0, 2), 'm, clear height', round(old + 2.4 - sill, 2), flush=True)
