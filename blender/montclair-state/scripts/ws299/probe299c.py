# ws299 probe (no save): the Kasser stair's top landing face (Kasser_step_concrete_cm, z 130.25) vs the deck z around its edge
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
SRC='/workspace/nj-scenes/montclair-state/montclair_state_ws299a.blend'
with bpy.data.libraries.load(SRC, link=False) as (fr,to): to.objects=['Alexander Kasser Theater roof (LiDAR)','COLE_plaza_deck_bs']
K,D=to.objects
for o in (K,D): bpy.context.scene.collection.objects.link(o)
print('KMODS',[m.type for m in K.modifiers])
dg=bpy.context.evaluated_depsgraph_get(); bv=BVHTree.FromObject(D,dg); dm=D.matrix_world; di=dm.inverted()
def dz(x,y):
    h=bv.ray_cast(di@Vector((x,y,200)),Vector((0,0,-1)))
    return round((dm@h[0]).z,3) if h[0] else None
me=K.data; m=K.matrix_world
for p in me.polygons:
    c=m@p.center
    if -190<c.x<-184 and -68<c.y<-61 and abs(c.z-130.25)<0.02 and p.area>5:
        vs=[m@me.vertices[i].co for i in p.vertices]
        print('FACE',p.index,'area',round(p.area,2),'nverts',len(vs))
        for v in vs: print('V',round(v.x,2),round(v.y,2),round(v.z,3),'deck',dz(v.x,v.y),'deck 0.3m out?')
        # sample deck along edges, 0.15 m outward
        cen=sum(vs,Vector())/len(vs)
        for i in range(len(vs)):
            a,b=vs[i],vs[(i+1)%len(vs)]
            for t in (0.1,0.3,0.5,0.7,0.9):
                q=a.lerp(b,t); o=(q-cen); o.z=0; o.normalize(); q2=q+o*0.15
                print('EDGE',i,t,round(q.z,3),'deck_out',dz(q2.x,q2.y),'deck_in',dz(q.x-o.x*0.15,q.y-o.y*0.15))
        # side faces connected below this face
        idx=set(p.vertices)
        sides=[s for s in me.polygons if s.index!=p.index and len(idx & set(s.vertices))>=2]
        for s in sides:
            zs=[(m@me.vertices[i].co).z for i in s.vertices]; print('SIDE',s.index,round(min(zs),3),round(max(zs),3),round((m.to_3x3()@s.normal).z,2))
