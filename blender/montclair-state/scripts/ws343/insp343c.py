import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OB=bpy.data.objects
Wn=Vector((0.9733,-0.2303)); W0=Vector((-96.94,-79.7)); tt=Vector((0.2303,0.9733))
def bvh(o):
    M=o.matrix_world; return BVHTree.FromPolygons([M@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])
B={n:bvh(OB[n]) for n in ['Terrain_LiDAR_DTM_1m','WS330_Cole_north_bed_east_recess_UNVERIFIED']}
for n in ['WS339_Cole_addition_E_plinth_UNVERIFIED','WS339_Cole_addition_E_service_panel_UNVERIFIED']:
    o=OB[n]; me=o.data
    print('OBJ',n,'v',len(me.vertices),'f',len(me.polygons),'mats',[m.name for m in me.materials],'coll',[c.name for c in o.users_collection])
for s in np.arange(-3.6,6.01,0.4):
    for oo in (0.2,0.6,1.0):
        q=W0+tt*s+Wn*oo; r=[]
        for k,b in B.items():
            h=b.ray_cast(Vector((q.x,q.y,250)),Vector((0,0,-1))); r.append(round(h[0].z,2) if h[0] else None)
        print('G',round(s,1),oo,r)
# panel landing verts
o=OB['WS339_Cole_addition_E_service_panel_UNVERIFIED']
zs=[ (o.matrix_world@v.co) for v in o.data.vertices]
for p in o.data.polygons:
    if p.material_index==2:
        c=o.matrix_world@p.center; d=c.to_2d()-W0
        print('LAND',round(d.dot(tt),2),round(d.dot(Wn),2),round(c.z,2),tuple(round(x,2) for x in p.normal))
pl=OB['WS339_Cole_addition_E_plinth_UNVERIFIED']
for v in pl.data.vertices:
    c=pl.matrix_world@v.co; d=c.to_2d()-W0; s=d.dot(tt); oo=d.dot(Wn)
    if abs(oo-0.13)<0.01 and c.z>130 and -4<s<4: print('PL',round(s,2),round(oo,2),round(c.z,3))
