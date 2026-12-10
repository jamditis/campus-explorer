import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import bmesh
OB=bpy.data.objects; pb=OB['WS330_Cole_east_block_wall_pebble_strip_UNVERIFIED']; me=pb.data
Wn=Vector((0.9733,-0.2303)); W0=Vector((-96.94,-79.7)); tt=Vector((0.2303,0.9733))
for p in me.polygons:
    if p.material_index==2:
        cs=[me.vertices[i].co for i in p.vertices]; os_=[(v.xy-W0).dot(Wn) for v in cs]; c=sum(cs,Vector())/4
        print('W s%.2f o %.3f..%.3f nz %.2f'%((c.xy-W0).dot(tt),min(os_),max(os_),p.normal.z))
o=OB['WS339_Cole_addition_E_plinth_UNVERIFIED']; bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); t=BVHTree.FromBMesh(bm)
for s in (-3,-1.5,0,2,4):
    q=W0+tt*s+Wn*0.25; org=Vector((q.x,q.y,0)); 
    for z in (132.5,132.8,133.0,133.3,133.6):
        org.z=z; r=t.ray_cast(org,Vector((-Wn.x,-Wn.y,0)),1.0); print('R',s,z,r[3] if r[0] else None)
