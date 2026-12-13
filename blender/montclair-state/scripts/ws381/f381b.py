# ws381 f381b (= f381a with a rounder, taller profile: trial 2036 showed the 6 cm crown barely reads):  half-round hip ridge cap on the CCIS high block's NE hip (WS374 east slope meets the WS374 north hip;
# insp381a.out: hip edge (u 18.3, v 57.2, z 154.6) -> (u 12.6, v 52.0, z 157.0), the only uncapped hip on the high block; the NW hip
# got one in ws379 (f379c), the E bay roof has half-round hip/ridge caps (photo 09, ws362/ws363)). Same profile as ws379:
# 0.26 m wide, crown 6 cm above the hip line, edges 1-2 cm above the roof on each side (side heights ray-cast onto the WS374 roof).
# Own mesh + own material copy of the WS374 roof tile. UNVERIFIED: no photo of this hip (cap by consistency with the E bay and NW hip).
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def W(u,v,z): p=O+U*u+V*v; return Vector((p.x,p.y,z))
roof=bpy.data.objects['WS374_CCIS_high_block_E_roof_slope_hip_LIDAR_UNVERIFIED']
bm0=bmesh.new(); bm0.from_mesh(roof.data); bm0.transform(roof.matrix_world)
tree=BVHTree.FromBMesh(bm0)
def zr(u,v):
    p=W(u,v,170.0); h=tree.ray_cast(p,Vector((0,0,-1)),40)
    return h[0].z if h[0] is not None else None
A=(18.3,57.2,154.6); B=(12.6,52.0,157.0)
du,dv=B[0]-A[0],B[1]-A[1]; L=(du*du+dv*dv)**0.5; tu,tv=du/L,dv/L; nu,nv=-tv,tu
me=bpy.data.meshes.new('WS381_CCIS_high_block_NE_hip_ridge_cap_UNVERIFIED'); bm=bmesh.new()
R=[]; N=24
for i in range(N+1):
    s=0.06+(L-0.12)*i/N
    u=A[0]+tu*s; v=A[1]+tv*s; zc=A[2]+(B[2]-A[2])*s/L
    import math
    row=[]
    for k in range(7):
        t=math.pi*k/6; off=0.15*math.cos(t)
        uu,vv=u+nu*off,v+nv*off; zz=zr(uu,vv)
        if zz is None: row=None; break
        base=zz+0.01 if k in (0,6) else max(zz+0.01, zc)
        row.append(bm.verts.new(W(uu,vv,max(zz+0.01, zc+0.02+0.10*math.sin(t)) if k not in (0,6) else zz+0.01)))
    if row is None: print('F381B miss at s %.2f'%s,flush=True); continue
    R.append(tuple(row))
for i in range(len(R)-1):
    for j in range(6):
        bm.faces.new([R[i][j],R[i][j+1],R[i+1][j+1],R[i+1][j]])
for r in (R[0],R[-1]): bm.faces.new(list(r))
bm.normal_update()
for f in bm.faces:
    if f.calc_area()>0 and f.normal.z<-0.2: f.normal_flip()
bm.to_mesh(me); bm.free(); bm0.free()
src=bpy.data.materials['WS374_CCIS_high_block_E_roof_tile']; mm=src.copy(); mm.name='WS381_CCIS_NE_hip_cap_tile'
me.materials.append(mm); me['own_mesh']=1
ob=bpy.data.objects.new(me.name,me)
for c in roof.users_collection: c.objects.link(ob)
print('F381B cap stations',len(R),'faces',len(me.polygons),'L %.2f'%L,flush=True)
