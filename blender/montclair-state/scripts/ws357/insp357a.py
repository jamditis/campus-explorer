# ws357 insp357a: connected islands of the QF CCIS red-frames object above the E bay (u>17.28 any vert, z>153.3, v 7..21.5): bbox, materials, faces
import bpy, bmesh, collections
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
ob=bpy.data.objects['QF_CCIS_windows_red_frames_spandrels_brackets_photo']; mw=ob.matrix_world
print('INSP mods',[(m.type,m.name,getattr(m,'node_group',None) and m.node_group.name) for m in ob.modifiers])
bm=bmesh.new(); bm.from_mesh(ob.data); bm.faces.ensure_lookup_table()
seen=set()
for f in bm.faces:
    if f.index in seen: continue
    isl=[];st=[f];seen.add(f.index)
    while st:
        g=st.pop(); isl.append(g)
        for e in g.edges:
            for h in e.link_faces:
                if h.index not in seen: seen.add(h.index); st.append(h)
    P=[uvz(mw@v.co) for g in isl for v in g.verts]
    us=[p[0] for p in P]; vs=[p[1] for p in P]; zs=[p[2] for p in P]
    if max(us)>17.28 and max(zs)>153.3 and min(vs)<21.5 and max(vs)>7:
        m=collections.Counter(ob.data.materials[g.material_index].name for g in isl)
        print('ISL first %d n %d u %.2f..%.2f v %.2f..%.2f z %.2f..%.2f %s'%(isl[0].index,len(isl),min(us),max(us),min(vs),max(vs),min(zs),max(zs),dict(m)))
