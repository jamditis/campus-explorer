# ws358 f358a: CCIS E face first bay (Joe's photo 09): ~0.25 m of stucco wall shows between the 4th-floor window heads and the dark-red soffit; the model's wall stopped at the heads.
# Raise the ws356 eave (slab + brackets) by DZ=0.25 and fill the gap with a stucco wall band; carry the roof eave, coping and downpipe top up so nothing hangs under the new soffit.
# UNVERIFIED: DZ is a photo-proportion estimate (soffit ~ one fascia height above the heads in the full-res crop).
import bpy, bmesh
from mathutils import Vector
DZ=0.25
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def P(u,v,z): return O+U*u+V*v+Vector((0,0,z))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
def wallu(v): return 17.20+(v-11.05)*(0.03/8.08)
ob=bpy.data.objects
# 1 eave up
e=ob['WS356_CCIS_E_bay_deep_eave_PH09_UNVERIFIED']; e.location.z+=DZ
# 2 wall band
sk=ob['QF_CCIS_stucco_skin_recessed_openings_photo']
import collections
cnt=collections.Counter(p.material_index for p in sk.data.polygons if abs((sk.matrix_world.to_3x3()@p.normal).normalized().z)<0.3)
mat=sk.data.materials[cnt.most_common(1)[0][0]]
me=bpy.data.meshes.new('WS358_CCIS_E_bay_wall_band_above_heads_PH09_UNVERIFIED'); me.materials.append(mat)
bm=bmesh.new(); uvl=bm.loops.layers.uv.verify()
v0,v1,z0,z1,ub=8.40,20.30,154.215,154.20+DZ+0.02,16.93
sec=lambda v:[(ub,z0),(wallu(v)+0.004,z0),(wallu(v)+0.004,z1),(ub,z1)]
A=[bm.verts.new(P(u,v0,z)) for u,z in sec(v0)]; B=[bm.verts.new(P(u,v1,z)) for u,z in sec(v1)]
fs=[bm.faces.new(A),bm.faces.new(list(reversed(B)))]+[bm.faces.new([A[i],A[(i+1)%4],B[(i+1)%4],B[i]]) for i in range(4)]
for f in fs:
    for l in f.loops:
        u,v,z=uvz(l.vert.co); l[uvl].uv=((v+u)*0.5,z*0.5)
bmesh.ops.recalc_face_normals(bm,faces=fs); bm.to_mesh(me); bm.free()
wb=bpy.data.objects.new(me.name,me); sk.users_collection[0].objects.link(wb)
print('F358A band mat',mat.name,'faces',len(me.polygons))
# 3 LiDAR roof eave: ramp up behind the wall, push the overhang verts inside the raised slab (soffit 154.45)
r=ob['Center for Computing and Information Science roof (LiDAR)']; mw=r.matrix_world; mi=mw.inverted(); n=0
for vt in r.data.vertices:
    w=mw@vt.co; u,v,z=uvz(w)
    if not (8.45<v<20.25 and 16.2<u<17.95): continue
    if u>17.24 and z<154.20+DZ+0.01: z2=154.47+(z-153.20)*0.05
    else: t=min(1,(u-16.2)/1.0); z2=z+DZ*(3*t*t-2*t*t*t)
    vt.co=mi@Vector((w.x,w.y,z2)); n+=1
r.data.update(); print('F358A roof verts',n)
# 4 coping caps/strips that ran out over the old eave: lift with the eave (inside the slab)
for nm in ('ek coping caps Center for Computing and Information Science (ge','el coping strips Center for Computing and Information Science ('):
    c=[o for o in ob if o.name.startswith(nm)][0]; mw=c.matrix_world; mi=mw.inverted()
    sel=set()
    for vt in c.data.vertices:
        u,v,z=uvz(mw@vt.co)
        if u>17.25 and 8.4<v<20.3 and 154.0<z<154.45: sel.add(vt.index)
    cross=[ed for ed in c.data.edges if (ed.vertices[0] in sel)!=(ed.vertices[1] in sel)]
    far=[ed for ed in cross if abs(uvz(mw@c.data.vertices[ed.vertices[0]].co)[0]-uvz(mw@c.data.vertices[ed.vertices[1]].co)[0])>0.6]
    for i in sel:
        vt=c.data.vertices[i]; w=mw@vt.co; vt.co=mi@Vector((w.x,w.y,w.z+DZ))
    c.data.update(); print('F358A coping',c.name[:20],'lifted',len(sel),'cross',len(cross),'far',len(far))
# 5 downpipe top (ended at 154.42 under the old soffit)
d=ob['QG_CCIS_red_downpipes_photo_positions_UNVERIFIED']; mw=d.matrix_world; mi=mw.inverted(); k=0
for vt in d.data.vertices:
    w=mw@vt.co; u,v,z=uvz(w)
    if 17.2<u<17.45 and 9.9<v<10.4 and z>154.40: vt.co=mi@Vector((w.x,w.y,z+DZ)); k+=1
d.data.update(); print('F358A downpipe top verts',k)
assert 0<n<120 and k>0
