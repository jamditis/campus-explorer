# sbx-cesouth S12 (merge208 CHAIN, after S03/S03b): the Cole Hall north addition's three gable arched windows each
# carried a stucco surround ring (0.3 m wide, 10 cm proud, back face flush with the wall). Only its lit side read in
# the viewer, as a thin half-outline beside two of the arches. The ring is removed; the white frame, mullions, glass
# and keystone stay. Fewer faces, no new material.
import bpy, bmesh
TAG = 'FSOUTH12'
NAMES = ['WS6_Cole_gable_arched_window_UNVERIFIED',
         'S03_Cole_addition_gable_arched_window_W_UNVERIFIED',
         'S03_Cole_addition_gable_arched_window_E_UNVERIFIED']
STUCCO = 'COLE_stucco_plain_bq'
objs = []
for nm in NAMES:
    o = bpy.data.objects.get(nm)
    if o is None: raise SystemExit(TAG + ' missing ' + nm)
    objs.append(o)
done = set(); total = 0
for o in objs:
    me = o.data
    if me.name in done: continue
    done.add(me.name)
    names = [m.name if m else '' for m in me.materials]
    if STUCCO not in names: print(TAG, o.name, 'no stucco slot, skipped', flush=True); continue
    si = names.index(STUCCO)
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    seen = set(); comps = []
    for f0 in bm.faces:
        if f0.index in seen or f0.material_index != si: continue
        st = [f0]; comp = []; seen.add(f0.index)
        while st:
            f = st.pop(); comp.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen and g.material_index == si: seen.add(g.index); st.append(g)
        comps.append(comp)
    ring = max(comps, key=len)          # the surround (81 faces); the 6-face keystone stays
    if len(ring) < 20: print(TAG, o.name, 'no ring found, skipped', flush=True); bm.free(); continue
    bmesh.ops.delete(bm, geom=ring, context='FACES')
    bm.to_mesh(me); bm.free(); me.update()
    total += len(ring)
    print(TAG, o.name, 'mesh', me.name, 'ring faces removed', len(ring), 'faces now', len(me.polygons), flush=True)
print(TAG, 'meshes', len(done), 'faces removed', total, flush=True)
