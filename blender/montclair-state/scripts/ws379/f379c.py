# ws379 f379c: clean north hip face for the west part. Trial 1641 showed a lumpy dent where the lifted WS368 tile has holes/odd
# verts and the old scan roof fills in (insp379c.out). (1) WS368 hip tile verts in u -5..1.25, v 52.3..56.25 clamped to the refit
# surface (min of west slope 156.21 + 0.45 u and the hip plane); (2) a plain tile surface 1 cm above the hip plane from the new
# hip line (0.45 u + 0.67 v = 35.565) to u 1.25, v 52.8..56.25, added to the WS379 object (material 0, tile).
import bpy, bmesh
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def W(u,v,z): p=O+U*u+V*v; return Vector((p.x,p.y,z))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
zW=lambda u: 156.21+0.45*u if u<0.3 else 1e9
zN=lambda v: min(156.90,156.6-0.67*(v-52.5))
z68=lambda v: 156.92-0.42*(v-49.5)
surf=lambda u,v: max(min(zW(u),z68(v)),min(zW(u),zN(v)))
o=bpy.data.objects['WS368_CCIS_N_end_hip_tile_ORTHO_UNVERIFIED']; mw=o.matrix_world; mwi=mw.inverted(); n=0; mx=0
for v in o.data.vertices:
    p=mw@v.co; u,vv,z=uvz(p)
    if -5<u<1.25 and 52.3<vv<56.25 and z>153.9:
        s=surf(u,vv)
        if z>s+0.001: v.co=mwi@Vector((p.x,p.y,s)); n+=1; mx=max(mx,z-s)
o.data.update(); print('F379C WS368 verts clamped',n,'max %.3f'%mx,flush=True)
o=bpy.data.objects['WS379_CCIS_high_block_N_hip_W_part_refit_LIDAR_UNVERIFIED']
bm=bmesh.new(); bm.from_mesh(o.data)
vs=[52.8+0.25*i for i in range(14)]+[56.25]
hl=lambda v: max(-4.6,(35.565-0.67*v)/0.45)
rows=[(bm.verts.new(W(hl(v),v,zN(v)+0.01)),bm.verts.new(W(1.25,v,zN(v)+0.01))) for v in vs]
for i in range(len(vs)-1):
    a,b=rows[i]; c,d=rows[i+1]
    f=bm.faces.new([a,b,d,c]); f.material_index=0
bm.normal_update()
for f in bm.faces:
    if f.material_index==0 and len(f.verts)==4 and f.normal.z<0 and f.verts[0] in {x for r in rows for x in r}: f.normal_flip()
bm.to_mesh(o.data); bm.free(); o.data.update()
print('F379C patch faces',len(vs)-1,'WS379 faces',len(o.data.polygons),flush=True)
# (3) hip ridge cap along the new hip line (covers the dark seam between the patch and the west slope seen in trial 1643):
# 0.26 m wide, crown 6 cm above the hip line, edges 1 cm above the roof on each side; tile material.
o=bpy.data.objects['WS379_CCIS_high_block_N_hip_W_part_refit_LIDAR_UNVERIFIED']
bm=bmesh.new(); bm.from_mesh(o.data)
d=Vector((-0.67,0.45,0)); d.normalize()   # along the hip line in (u,v) (perpendicular to (0.45,0.67))
nrm=Vector((0.45,0.67,0)); nrm.normalize()
roof=lambda u,v: min(zW(u),zN(v))
cv=[52.7+0.25*i for i in range(14)]+[56.2]
R=[]
for v in cv:
    u=(35.565-0.67*v)/0.45
    if u<-4.6: break
    c=(u,v); a=(u-nrm.x*0.13,v-nrm.y*0.13); b=(u+nrm.x*0.13,v+nrm.y*0.13)
    R.append((bm.verts.new(W(a[0],a[1],roof(*a)+0.02)),bm.verts.new(W(u,v,roof(u,v)+0.07)),bm.verts.new(W(b[0],b[1],roof(*b)+0.02))))
for i in range(len(R)-1):
    for j in (0,1):
        f=bm.faces.new([R[i][j],R[i][j+1],R[i+1][j+1],R[i+1][j]]); f.material_index=0
for r in (R[0],R[-1]):
    f=bm.faces.new(list(r)); f.material_index=0
bm.normal_update()
for f in bm.faces:
    if f.calc_area()>0 and f.normal.z<-0.2: f.normal_flip()
bm.to_mesh(o.data); bm.free(); o.data.update()
print('F379C ridge cap segments',len(R)-1,'WS379 faces',len(o.data.polygons),flush=True)

# (4) west slope patch, 1 cm above the west slope plane (156.21 + 0.45 u), u -4.6 .. min(0.3, new hip line), v 51.0..56.2:
# ray379a.out showed the dark seam at u -1.2..-2.3, v 52..53.4 is the old scan roof seen through the WS368 tile along the OLD hip line.
o=bpy.data.objects['WS379_CCIS_high_block_N_hip_W_part_refit_LIDAR_UNVERIFIED']
bm=bmesh.new(); bm.from_mesh(o.data)
vs=[51.0+0.25*i for i in range(21)]+[56.2]
rows=[]
for v in vs:
    ue=min(0.2999,(35.565-0.67*v)/0.45)
    if ue<=-4.55: break
    rows.append((bm.verts.new(W(-4.6,v,156.21+0.45*-4.6+0.01)),bm.verts.new(W(ue,v,156.21+0.45*ue+0.01))))
for i in range(len(rows)-1):
    a,b=rows[i]; c,d=rows[i+1]
    f=bm.faces.new([a,b,d,c]); f.material_index=0
bm.normal_update()
for f in bm.faces:
    if f.normal.z<-0.2: f.normal_flip()
bm.to_mesh(o.data); bm.free(); o.data.update()
print('F379C west patch rows',len(rows),'WS379 faces',len(o.data.polygons),flush=True)
