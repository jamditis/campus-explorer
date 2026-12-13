# ws374 f374c: windows on the new north wall (v 56.55 face, u 3.0..17.25). No photo of this face; the window columns are copied from the
# new east wall windows (f374b, which are the diagonal cover wall's windows): parts whose centre lies in v 40.0..51.5 on the east wall are
# turned 90 degrees to face north and laid along the north wall, east-wall v mapped to north-wall u = 17.25 - (v - 38.5), outermost point
# 0.05 m proud of the face. Same z. Skips anything that would land west of u 4.0 (stair tower). UNVERIFIED (count/positions).
import bpy, bmesh
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uv(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V)
def W(u,v,z): p=O+U*u+V*v; return Vector((p.x,p.y,z))
src=bpy.data.objects['WS374_CCIS_high_block_E_wall_windows_copied_UNVERIFIED']
bm=bmesh.new(); bm.from_mesh(src.data); bm.transform(src.matrix_world); bm.verts.ensure_lookup_table()
seen=set(); parts=[]
for v0 in bm.verts:
    if v0.index in seen: continue
    st=[v0]; comp=[]; seen.add(v0.index)
    while st:
        a=st.pop(); comp.append(a)
        for e in a.link_edges:
            b=e.other_vert(a)
            if b.index not in seen: seen.add(b.index); st.append(b)
    parts.append(comp)
keep=set(); n=0
for comp in parts:
    UVs=[uv(v.co) for v in comp]
    cu=sum(a for a,_ in UVs)/len(UVs); cv=sum(b for _,b in UVs)/len(UVs)
    if not (40.0<cv<51.5): continue
    nu_=17.25-(cv-38.5)
    if nu_<4.0: continue
    new=[(-(b-cv),(a-cu),v.co.z) for (a,b),v in zip(UVs,comp)]   # +u normal -> +v normal
    outer=max(r[1] for r in new)
    for (ru,rv,z),v in zip(new,comp):
        v.co=W(nu_+ru,56.60+rv-outer,z); keep.add(v.index)
    n+=1
bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.index not in keep],context='VERTS')
me=bpy.data.meshes.new('WS374_CCIS_high_block_N_wall_windows_copied_UNVERIFIED'); bm.to_mesh(me); bm.free()
for m in src.data.materials: me.materials.append(m)
o=bpy.data.objects.new(me.name,me)
for c in src.users_collection: c.objects.link(o)
print('F374C window parts',n,'faces',len(me.polygons),flush=True)
assert n>=6
