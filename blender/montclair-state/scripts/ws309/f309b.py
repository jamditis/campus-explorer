# ws309 f309b (merge208 CHAIN, on ws309a): photo 01 shows the east stair's treads running right up to the ramp's north wall
# (no wide white block between them). So: the walls object is rebuilt without the cap slab and the falling cheek wall; new
# WS309_Kasser_E_stair_S_end_extension_PH01 continues each east-stair tread south from d -1.38 to the north wall (d 0.35),
# tread heights sampled from the Kasser mesh (ray at d -2.0, every 5 cm, runs of equal height); a landing north wall
# (d -1.40..-1.10, s -1.5..1.5) closes the landing; a third diagonal guard runs along the stair-top edge above the landing (s 1.45).
import bpy, bmesh, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TAG='F309B'; OB=bpy.data.objects; MA=bpy.data.materials
P0=Vector((-187.0,-57.87,0)); U=Vector((0.9662,-0.2577,0)); NN=Vector((-0.2577,-0.9662,0))
def W(s,d,z): return P0+U*s+NN*d+Vector((0,0,z))
M_STEP=MA['Kasser_step_concrete_cm']; M_WALL=MA['Arcade_stucco_white_ck']; M_RAIL=MA['Arcade_rail_maroon_ck']
S0,S1,SL=-1.2,8.8,1.5
col=bpy.data.collections['WS309_Kasser_ADA_ramp_EW_JOE20261203']
SRC='Joe photo 01 2026-12-03 (treads meet the ramp north wall) + Kasser mesh tread heights; ws309 f309b'
def box(b,s0,s1,d0,d1,z0,z1,mi=0):
    vs=[b.verts.new(W(s,d,z)) for z in (z0,z1) for d in (d0,d1) for s in (s0,s1)]
    for fi in ((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)): b.faces.new([vs[i] for i in fi]).material_index=mi
def mk(name,b,mats):
    bmesh.ops.recalc_face_normals(b,faces=b.faces); me=bpy.data.meshes.new(name); b.to_mesh(me); b.free()
    for m in mats: me.materials.append(m)
    o=bpy.data.objects.new(name,me); col.objects.link(o); o['source']=SRC; return o
old=OB['WS309_Kasser_ADA_ramp_EW_walls_PH01_LIDAR_UNVERIFIED_ht']; nm=old.name; om=old.data; OB.remove(old,do_unlink=True); bpy.data.meshes.remove(om)
b=bmesh.new()
box(b,S0-0.3,S1,2.45,2.75,129.95,131.95)
box(b,SL,S1,0.35,0.65,129.95,131.95)
box(b,S0-0.3,S0,-1.40,2.45,129.95,131.95)
box(b,S0-0.3,SL,-1.40,-1.10,129.95,131.95)
mk(nm,b,[M_WALL])
# tread heights from the Kasser mesh
K=OB['Alexander Kasser Theater roof (LiDAR)']; dg=bpy.context.evaluated_depsgraph_get()
bv=BVHTree.FromObject(K,dg); wi=K.matrix_world.inverted()
def zk(s,d):
    h=bv.ray_cast(wi@W(s,d,140),(wi.to_3x3()@Vector((0,0,-1))).normalized())
    return (K.matrix_world@h[0]).z if h[0] else None
smp=[]; s=SL
while s<13.2:
    smp.append((s,zk(s,-2.0))); s+=0.05
runs=[]
for s,z in smp:
    if z is None or z<130.0: z=None
    if runs and z is not None and runs[-1][2] is not None and abs(runs[-1][2]-z)<0.012: runs[-1][1]=s+0.05
    else: runs.append([s,s+0.05,z])
runs=[r for r in runs if r[2] is not None and r[1]-r[0]>0.1]
print(TAG,'tread runs',[(round(a,2),round(c,2),round(z,3)) for a,c,z in runs])
b=bmesh.new()
for a,c,z in runs: box(b,a,c,-1.38,0.35,129.95,z)
mk('WS309_Kasser_E_stair_S_end_extension_PH01_UNVERIFIED',b,[M_STEP])
# guard along the stair-top edge above the landing
def guard(name,A,B,zb,h=1.0,n=6):
    b=bmesh.new(); A=Vector(A); B=Vector(B); Z=Vector((0,0,1))
    def bar(p,q,r):
        dv=(q-p).normalized(); ax=Vector((0,0,1)) if abs(dv.z)<0.9 else Vector((1,0,0)); u=dv.cross(ax).normalized(); v=dv.cross(u).normalized()
        R=[[b.verts.new(pp+(u*math.cos(2*math.pi*k/6)+v*math.sin(2*math.pi*k/6))*r) for k in range(6)] for pp in (p,q)]
        for k in range(6): b.faces.new((R[0][k],R[0][(k+1)%6],R[1][(k+1)%6],R[1][k]))
        b.faces.new(R[0][::-1]); b.faces.new(R[1])
    bar(A+Z*zb,A+Z*(zb+h),0.025); bar(B+Z*zb,B+Z*(zb+h),0.025); bar(A+Z*(zb+h),B+Z*(zb+h),0.022); bar(A+Z*(zb+0.1),B+Z*(zb+0.1),0.016)
    for i in range(n): bar(A.lerp(B,i/n)+Z*(zb+0.1),A.lerp(B,(i+1)/n)+Z*(zb+h),0.014)
    return mk(name,b,[M_RAIL])
zt=runs[0][2] if runs else 131.8
a=W(SL+0.06,-1.25,0); c=W(SL+0.06,0.30,0)
guard('WS309_Kasser_landing_E_guard_diag_maroon_PH01_UNVERIFIED',(a.x,a.y,0),(c.x,c.y,0),zt,1.0,5)
print(TAG,'first tread z',round(zt,3),'objects',len(col.objects))
