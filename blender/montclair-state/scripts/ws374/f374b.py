# ws374 f374b: windows on the new east wall. No photo of this face; the rhythm is copied from the windows already on the diagonal
# east cover wall (QF_qe_cover_wall_windows_kept_red_UNVERIFIED, ws3xx), which the new wall now hides: every loose window part within
# 0.6 m of the diagonal plane (n = (0.92, 0.39) in the bay frame, d ~24.2) is copied, turned 23 degrees onto the u axis about its own
# centre, and set so its outermost point sits 0.05 m proud of the new wall face (u 17.25). Same v, same z. UNVERIFIED (window count/positions).
import bpy, bmesh, math
from mathutils import Vector, Matrix
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uv(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V)
def W(u,v,z): p=O+U*u+V*v; return Vector((p.x,p.y,z))
src=bpy.data.objects['QF_qe_cover_wall_windows_kept_red_UNVERIFIED']
nu,nv=0.92,0.39; L=math.hypot(nu,nv); nu,nv=nu/L,nv/L; D=24.2
bm=bmesh.new(); bm.from_mesh(src.data); bm.transform(src.matrix_world)
bm.verts.ensure_lookup_table()
seen=set(); parts=[]
for v0 in bm.verts:
    if v0.index in seen: continue
    stack=[v0]; comp=[]; seen.add(v0.index)
    while stack:
        a=stack.pop(); comp.append(a)
        for e in a.link_edges:
            b=e.other_vert(a)
            if b.index not in seen: seen.add(b.index); stack.append(b)
    parts.append(comp)
keep=set(); n=0
ang=math.atan2(nv,nu)  # rotate normal onto +u: by -ang in the bay frame
ca,sa=math.cos(-ang),math.sin(-ang)
for comp in parts:
    UVs=[uv(v.co) for v in comp]
    dist=[nu*a+nv*b-D for a,b in UVs]
    if max(abs(x) for x in dist)>0.6: continue
    if min(v.co.z for v in comp)<141.5: continue
    cu=sum(a for a,_ in UVs)/len(UVs); cv=sum(b for _,b in UVs)/len(UVs)
    if not (23.6<cv<55.8): continue
    new=[]
    for (a,b),v in zip(UVs,comp):
        du,dv=a-cu,b-cv; ru,rv=du*ca-dv*sa, du*sa+dv*ca; new.append((ru,rv,v.co.z))
    outer=max(r[0] for r in new)
    for (ru,rv,z),v in zip(new,comp):
        v.co=W(17.30+ru-outer,cv+rv,z)
        keep.add(v.index)
    n+=1
bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.index not in keep],context='VERTS')
me=bpy.data.meshes.new('WS374_CCIS_high_block_E_wall_windows_copied_UNVERIFIED'); bm.to_mesh(me); bm.free()
for m in src.data.materials: me.materials.append(bpy.data.materials['WS374_CCIS_high_block_E_wall_stucco'] if m.name=='QE_CCIS_stucco_no_shader_windows_UNVERIFIED' else m)
o=bpy.data.objects.new(me.name,me)
for c in src.users_collection: c.objects.link(o)
print('F374B window parts',n,'faces',len(me.polygons),flush=True)
assert n>=6
