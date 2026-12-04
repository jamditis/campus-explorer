# ws315 f315c (after f315b; self-review of the ws315b WIPs): (1) the ws314 S retaining wall + coping stepped up in 1.5 m blocks
# (saw-tooth top in the E-end eye view); rebuilt with the same panels but a continuous sloped top following ztop(s), reveal joints
# kept; (2) sawcut joints on the new slab as thin dark strips (the UV joint material does not read at these distances):
# transverse every 1.5 m (photo 07 shows ~1.5 m bays) + one longitudinal joint at mid-width. Joint spacing UNVERIFIED.
import bpy, bmesh
from mathutils import Vector
TAG='F315C'; OB=bpy.data.objects; MA=bpy.data.materials
P0=Vector((-12.0,266.0,0)); U=Vector((0.913,-0.409,0)); NN=Vector((0.409,0.913,0))
def W(s,d,z): return P0+U*s+NN*d+Vector((0,0,z))
col=bpy.data.collections['WS314_SC_Annex_sunken_entry_JOE20261203']
def ztop(s): return 139.25 if s<=14 else (139.25-0.70*(s-14)/8 if s<22 else 138.55)
def prism(b,s0,s1,d0,d1,zb0,zb1,zt0,zt1):
    vs=[b.verts.new(W(s,d,z)) for s,d,z in ((s0,d0,zb0),(s1,d0,zb1),(s1,d1,zb1),(s0,d1,zb0),(s0,d0,zt0),(s1,d0,zt1),(s1,d1,zt1),(s0,d1,zt0))]
    for fi in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)): b.faces.new([vs[i] for i in fi])
def replace(name,b):
    bmesh.ops.recalc_face_normals(b,faces=b.faces); o=OB[name]; me=o.data; b.to_mesh(me); b.free(); me.update(); o['source']=o.get('source','')+' | ws315 f315c sloped top'; return o
n=int((27.4-0.9)/1.5)+1; ss=[0.9+i*(27.4-0.9)/n for i in range(n+1)]
b=bmesh.new(); bc=bmesh.new(); bj=bmesh.new()
for a,c in zip(ss,ss[1:]):
    za,zc=ztop(a),ztop(c)
    prism(b,a,c,0.4,0.9,136.4,136.4,za,zc)
    prism(bc,a,c,0.35,0.95,za,zc,za+0.07,zc+0.07)
    for k in (1,2):
        f=k/3; prism(bj,a,c,0.9,0.905,136.4+(za-136.4)*f-0.01,136.4+(zc-136.4)*f-0.01,136.4+(za-136.4)*f+0.01,136.4+(zc-136.4)*f+0.01)
for a in ss[1:-1]:
    prism(bj,a-0.01,a+0.01,0.9,0.905,137.0,137.0,ztop(a)-0.02,ztop(a)-0.02)
replace('WS314_SC_Annex_S_retaining_wall_UNVERIFIED',b); replace('WS314_SC_Annex_S_wall_coping_PH07_UNVERIFIED',bc); replace('WS314_SC_Annex_S_wall_reveal_joints_UNVERIFIED',bj)
# slab joints
S=OB['WS315_SC_Annex_walk_slab_concrete_sawcut_PH07_UNVERIFIED']
from mathutils.bvhtree import BVHTree
t=BVHTree.FromPolygons([S.matrix_world@v.co for v in S.data.vertices],[tuple(p.vertices) for p in S.data.polygons])
def zs(s,d):
    r=t.ray_cast(W(s,d,150),Vector((0,0,-1)),30); return None if r[0] is None else r[0].z
def dface(s): return 6.4 if s<8.0 else 6.4+0.0176*(s-8.0)
SF=1.15+11*0.34
bj=bmesh.new(); cnt=0
def strip(pts,hw):
    global cnt
    for (s0,d0),(s1,d1) in zip(pts,pts[1:]):
        z0,z1=zs(s0,d0),zs(s1,d1)
        if z0 is None or z1 is None: continue
        dv=Vector((s1-s0,d1-d0)).normalized(); nv=Vector((-dv.y,dv.x))*hw
        q=[(s0-nv.x,d0-nv.y,z0),(s1-nv.x,d1-nv.y,z1),(s1+nv.x,d1+nv.y,z1),(s0+nv.x,d0+nv.y,z0)]
        bj.faces.new([bj.verts.new(W(s,d,z+0.003)) for s,d,z in q]); cnt+=1
s=SF+1.5
while s<27.0:
    ds=[0.95+(dface(s)-0.05-0.95)*k/6 for k in range(7)]; strip([(s,d) for d in ds],0.006); s+=1.5
dm=lambda s: (0.9+dface(s))/2
ss2=[SF+0.05+k*0.5 for k in range(int((27.0-SF)/0.5))]
strip([(s,dm(s)) for s in ss2],0.006)
me=bpy.data.meshes.new('WS315_SC_Annex_walk_slab_sawcut_joints_UNVERIFIED'); bj.to_mesh(me); bj.free()
me.materials.append(MA.get('Paving_joint_groove') or MA['Arcade_joint_dark_ck'])
o=bpy.data.objects.new(me.name,me); col.objects.link(o); o['source']='ws315 f315c; photo 07 sawcut bays, spacing UNVERIFIED'
print(TAG,'joint quads',cnt,'non-up',sum(1 for p in me.polygons if p.normal.z<0.5))
