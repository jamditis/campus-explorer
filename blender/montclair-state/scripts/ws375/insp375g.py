import bpy, bmesh, collections
from mathutils import Vector
FILE='/workspace/nj-scenes/montclair-state/montclair_state_ws375b.blend'
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
NM=['WS374_CCIS_high_block_E_wall_windows_copied_UNVERIFIED','WS374_CCIS_high_block_N_wall_windows_copied_UNVERIFIED']
with bpy.data.libraries.load(FILE) as (a,b): b.objects=NM
for o in b.objects:
    mw=o.matrix_world; bm=bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    seen=set(); isl=[]
    for f in bm.faces:
        if f.index in seen: continue
        st=[f]; grp=[]; seen.add(f.index)
        while st:
            g=st.pop(); grp.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen: seen.add(h.index); st.append(h)
        pts=[uvz(mw@v.co) for g in grp for v in g.verts]
        mats=collections.Counter(o.data.materials[g.material_index].name[:18] for g in grp)
        isl.append((min(p[1] for p in pts),max(p[1] for p in pts),min(p[2] for p in pts),max(p[2] for p in pts),min(p[0] for p in pts),max(p[0] for p in pts),len(grp),dict(mats)))
    print('OBJ',o.name,'islands',len(isl))
    # cluster islands into window groups by overlapping v/z boxes (0.15 m tolerance)
    for i in isl:
        dv=i[1]-i[0]; dz=i[3]-i[2]
        print('  I v%.2f..%.2f z%.2f..%.2f u%.2f..%.2f n%d %s'%(i[0],i[1],i[2],i[3],i[4],i[5],i[6],i[7]))
