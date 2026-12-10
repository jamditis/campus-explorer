import bpy
from mathutils import Vector
OB=bpy.data.objects; pb=OB['WS330_Cole_east_block_wall_pebble_strip_UNVERIFIED']; me=pb.data
Wn=Vector((0.9733,-0.2303)); W0=Vector((-96.94,-79.7)); tt=Vector((0.2303,0.9733))
for p in me.polygons:
    if p.material_index in (0,2):
        cs=[me.vertices[i].co for i in p.vertices]; c=sum(cs,Vector())/len(cs); d=c.xy-W0
        s=d.dot(tt);o=d.dot(Wn)
        if -4<s<4 and abs(o)<3: print('Q',p.material_index,round(s,2),round(o,3),round(c.z,3),[ (round((v.xy-W0).dot(Wn),2)) for v in cs])
