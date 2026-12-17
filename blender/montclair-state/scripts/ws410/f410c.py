# ws410 f410c (CHAIN): Speech Building, after f410b. The coping strips on the high roof edges (el coping strips Speech Building)
# and the step parapet pieces (Roof_parapet, south step and east edge) still follow the old zigzag scan line, so the straightened
# steps still read as zigzag ribbons from above. Fix: rebuild those pieces as straight strips on the new step lines
# (west u 16.5, north v 164.25, south v 146.9, east outer parapet u 39.9..40.27), same heights, widths and materials.
import bpy, math, bmesh
from mathutils import Vector
A=math.radians(65.4-90); U=Vector((math.cos(A),math.sin(A),0)); V=Vector((-math.sin(A),math.cos(A),0))
def uv(p): return p.dot(U),p.dot(V)
def W(u,v,z): return U*u+V*v+Vector((0,0,z))
def parts(bm):
    seen=set(); out=[]
    for v in bm.verts:
        if v.index in seen: continue
        st=[v]; comp=[]; seen.add(v.index)
        while st:
            a=st.pop(); comp.append(a)
            for e in a.link_edges:
                b=e.other_vert(a)
                if b.index not in seen: seen.add(b.index); st.append(b)
        out.append(comp)
    return out
def box(bm,u0,u1,v0,v1,z0,z1,mi,src_faces):
    P=[W(u0,v0,z0),W(u1,v0,z0),W(u1,v1,z0),W(u0,v1,z0),W(u0,v0,z1),W(u1,v0,z1),W(u1,v1,z1),W(u0,v1,z1)]
    vs=[bm.verts.new(p) for p in P]
    F=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    for f in F:
        fc=bm.faces.new([vs[i] for i in f]); fc.material_index=mi
    for fc in src_faces: fc.smooth=False
# coping strips
nm='el coping strips Speech Building (generic, UNVERIFIED profile)'; o=bpy.data.objects[nm]; me=o.data; mw=o.matrix_world
assert me.users==1 and mw.is_identity if hasattr(mw,'is_identity') else True
bm=bmesh.new(); bm.from_mesh(me)
UW,VN,VS=16.5,164.25,146.9; WC=0.36
jobs=[]
for comp in parts(bm):
    P=[c.co for c in comp]
    if min(p.z for p in P)<145.9: continue
    us=[uv(p)[0] for p in P]; vs=[uv(p)[1] for p in P]
    if max(p.x for p in P)<60 or min(p.x for p in P)>110 or max(p.y for p in P)<105 or min(p.y for p in P)>155: continue
    cu=sum(us)/len(us); cv=sum(vs)/len(vs)
    if cu<19.0 and cv<163.0: k='W'
    elif cv>162.9 and cu<38.6: k='N'
    elif cv<148.6 and 18.0<cu<29.6: k='S'
    else: k='?'
    jobs.append((k,comp,min(us),max(us),min(vs),max(vs),min(p.z for p in P),max(p.z for p in P),comp[0].link_faces[0].material_index))
print('F410C coping parts',[(j[0],len(j[1]),[round(x,2) for x in j[2:8]]) for j in jobs],flush=True)
ext={'W':[j for j in jobs if j[0]=='W'],'N':[j for j in jobs if j[0]=='N'],'S':[j for j in jobs if j[0]=='S']}
for k,js in ext.items():
    if not js: continue
    mi=js[0][8]; z0=min(j[6] for j in js); z1=max(j[7] for j in js)
    if k=='W':
        v0=min(j[4] for j in js); v1=max(j[5] for j in js); v0=min(v0,VS-0.1); v1=max(v1,VN+0.1)
        box(bm,UW,UW+WC,v0,v1,z0,z1,mi,[]); print('F410C W strip v %.2f..%.2f'%(v0,v1),flush=True)
    elif k=='N':
        u0=UW; u1=39.9
        box(bm,u0,u1,VN-WC,VN,z0,z1,mi,[]); print('F410C N strip u %.2f..%.2f'%(u0,u1),flush=True)
    elif k=='S':
        u0=UW; u1=max(j[3] for j in js)
        box(bm,u0,u1,VS,VS+WC,z0,z1,mi,[]); print('F410C S strip u %.2f..%.2f'%(u0,u1),flush=True)
    for j in js:
        bmesh.ops.delete(bm,geom=j[1],context='VERTS')
bm.to_mesh(me); bm.free(); me.update()
# step parapet pieces on the south step and east edge
o=bpy.data.objects['Roof_parapet']; me=o.data; assert me.users==1
bm=bmesh.new(); bm.from_mesh(me)
dl=[]; info=[]
for comp in parts(bm):
    idx=sorted(c.index for c in comp)
    P=[c.co for c in comp]
    us=[uv(p)[0] for p in P]; vs=[uv(p)[1] for p in P]
    if idx[0] in (432,440):  # south step parapet
        info.append(('S',min(us),max(us),min(vs),max(vs),min(p.z for p in P),max(p.z for p in P),comp[0].link_faces[0].material_index)); dl+=comp
    elif idx[0]==568:  # east edge parapet
        info.append(('E',min(us),max(us),min(vs),max(vs),min(p.z for p in P),max(p.z for p in P),comp[0].link_faces[0].material_index)); dl+=comp
print('F410C parapet parts',[(i[0],)+tuple(round(x,2) for x in i[1:7]) for i in info],flush=True)
S=[i for i in info if i[0]=='S']
if S:
    u0=UW; u1=max(i[2] for i in S); v0=min(i[3] for i in S)-0.0
    dv=VS-u0*0  # south line
    # keep the parapet's offset from the old step line: old line ~147.2, new VS 146.9
    off_in=min(i[3] for i in S)-147.2; off_out=max(i[4] for i in S)-147.2
    box(bm,u0,u1,VS+off_in,VS+off_out,min(i[5] for i in S),max(i[6] for i in S),S[0][7],[])
    print('F410C S parapet u %.2f..%.2f v %.2f..%.2f'%(u0,u1,VS+off_in,VS+off_out),flush=True)
for i in info:
    if i[0]=='E':
        # east parapet: straighten onto u 39.9..40.27 between the south parapet end and the north parapet
        box(bm,39.9,40.27,i[3],i[4],i[5],i[6],i[7],[])
        print('F410C E parapet v %.2f..%.2f'%(i[3],i[4]),flush=True)
bmesh.ops.delete(bm,geom=dl,context='VERTS')
bm.to_mesh(me); bm.free(); me.update()
print('F410C done',flush=True)
