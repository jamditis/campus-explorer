# ws370 insp370b (read-only): QF windows object faces near the tower's NW top corner + their connected island
import bpy, bmesh
from mathutils import Vector
FILE='/workspace/nj-scenes/montclair-state/montclair_state_ws370a.blend'
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
NM=['QF_CCIS_windows_red_frames_spandrels_brackets_photo','QG_CCIS_red_downpipes_photo_positions_UNVERIFIED']
with bpy.data.libraries.load(FILE) as (a,b): b.objects=NM
for o in b.objects:
    mw=o.matrix_world; bm=bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    seed=[1029,1030,1031,1032] if o.name.startswith('QF') else [5]
    isl=set(); st=[bm.faces[i] for i in seed]
    while st:
        f=st.pop()
        if f.index in isl: continue
        isl.add(f.index)
        for e in f.edges:
            for g in e.link_faces:
                if g.index not in isl: st.append(g)
    print('OBJ',o.name,'island',len(isl))
    for i in sorted(isl)[:80]:
        f=bm.faces[i]; vs=[uvz(mw@v.co) for v in f.verts]
        n=(mw.to_3x3()@f.normal).normalized()
        print('  f%d %s u %.2f..%.2f v %.2f..%.2f z %.2f..%.2f n(u%.2f v%.2f z%.2f)'%(i,o.data.materials[f.material_index].name[:24],min(x[0] for x in vs),max(x[0] for x in vs),min(x[1] for x in vs),max(x[1] for x in vs),min(x[2] for x in vs),max(x[2] for x in vs),n.dot(U),n.dot(V),n.z))
