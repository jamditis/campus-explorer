# ws375 f375c: remove stray window bits on the WS374 east/north walls. The ws374 copy took window parts from the diagonal cover wall
# within 0.6 m of its plane, so a few windows came over without glass (a lone jamb, a stile, a head piece): they show as slits and
# small squares on the plain wall. Groups the loose parts into windows (boxes in the wall plane overlapping within 0.1 m) and deletes
# the groups that have no glass face.
import bpy, bmesh
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
for name,ax in (('WS374_CCIS_high_block_E_wall_windows_copied_UNVERIFIED',1),('WS374_CCIS_high_block_N_wall_windows_copied_UNVERIFIED',0)):
    o=bpy.data.objects[name]; mw=o.matrix_world
    bm=bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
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
        h=[p[ax] for p in pts]; z=[p[2] for p in pts]
        glass=any('glass' in o.data.materials[g.material_index].name.lower() for g in grp)
        isl.append([min(h),max(h),min(z),max(z),glass,grp])
    n=len(isl); par=list(range(n))
    def fd(i):
        while par[i]!=i: par[i]=par[par[i]]; i=par[i]
        return i
    t=0.1
    for i in range(n):
        for j in range(i+1,n):
            a=isl[i]; b=isl[j]
            if a[0]-t<b[1] and b[0]-t<a[1] and a[2]-t<b[3] and b[2]-t<a[3]: par[fd(i)]=fd(j)
    groups={}
    for i in range(n): groups.setdefault(fd(i),[]).append(i)
    kill=[]; ng=0
    for r,mem in groups.items():
        if not any(isl[i][4] for i in mem):
            ng+=1
            for i in mem: kill+=isl[i][5]
            print('F375C stray group',name[:30],'h %.2f..%.2f z %.2f..%.2f parts %d'%(min(isl[i][0] for i in mem),max(isl[i][1] for i in mem),min(isl[i][2] for i in mem),max(isl[i][3] for i in mem),len(mem)),flush=True)
    bmesh.ops.delete(bm,geom=list(set(kill)),context='FACES'); bm.to_mesh(o.data); bm.free(); o.data.update()
    print('F375C',name,'windows',len(groups),'stray groups removed',ng,'faces left',len(o.data.polygons),flush=True)
