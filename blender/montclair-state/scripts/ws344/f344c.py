# ws344 f344c: the brown sliver at the top right inside the service panel frame is TZ_Cole_north_addition_UNVERIFIED face 588
#     (material TZ_Cole_sill_drip_UNVERIFIED, z 134.93-135.01, s -1.54..1.55, 2 cm in front of the louvre backing): the bay-1
#     window sill drip ran 1.1 m into the panel opening. Its south end is pulled back to s -0.38, behind the panel's right jamb.
import bpy
from mathutils import Vector
TAG='F344C'; OB=bpy.data.objects
Wn=Vector((0.9733,-0.2303)); W0=Vector((-96.94,-79.7)); tt=Vector((0.2303,0.9733))
def SO(c): d=c.to_2d()-W0; return d.dot(tt), d.dot(Wn)
tz=OB['TZ_Cole_north_addition_UNVERIFIED']; me=tz.data; Mw=tz.matrix_world; Mi=Mw.inverted()
f=me.polygons[588]; assert me.materials[f.material_index].name=='TZ_Cole_sill_drip_UNVERIFIED'
ids=set(f.vertices)
# the drip may be a box: include verts of faces sharing an edge-loop with f588 at the same south end
for p in me.polygons:
    if p.material_index==f.material_index:
        cs=[Mw@me.vertices[i].co for i in p.vertices]
        if all(134.9<c.z<135.02 and -1.6<SO(c)[0]<1.6 and 0.0<SO(c)[1]<0.1 for c in cs): ids|=set(p.vertices)
n=0
for i in ids:
    c=Mw@me.vertices[i].co; s,o=SO(c)
    if s<-1.0:
        q=W0+tt*(-0.38)+Wn*o; me.vertices[i].co=Mi@Vector((q.x,q.y,c.z)); n+=1
me.update(); print(TAG,'sill drip verts moved',n,'of',len(ids),flush=True)
