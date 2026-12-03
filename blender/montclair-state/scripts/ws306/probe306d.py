# ws306 probe D (no save): Kasser roof-mesh faces in the facade frame (P0=(-187,-57.87), u=(0.9662,-0.2577), n=(-0.2577,-0.9662) south)
import bpy, collections
from mathutils import Vector
with bpy.data.libraries.load('/workspace/nj-scenes/montclair-state/montclair_state.blend') as (a,b): b.objects=['Alexander Kasser Theater roof (LiDAR)','COLE_plaza_deck_bs']
o=b.objects[0]; m=o.matrix_world; me=o.data
P0=Vector((-187.0,-57.87)); U=Vector((0.9662,-0.2577)); N=Vector((-0.2577,-0.9662))
def sd(w): q=Vector((w.x,w.y))-P0; return q.dot(U), q.dot(N)
A=collections.defaultdict(lambda:[0,1e9,-1e9,1e9,-1e9,1e9,-1e9])
for p in me.polygons:
    c=m@p.center; s,d=sd(c)
    if -4<s<10 and -1.5<d<10:
        k=(o.material_slots[p.material_index].name[:26], round(c.z,1), 'up' if p.normal.z>0.9 else ('dn' if p.normal.z<-0.9 else 'side'))
        r=A[k]; r[0]+=1
        for v in p.vertices:
            w=m@me.vertices[v].co; s,d=sd(w); r[1]=min(r[1],s); r[2]=max(r[2],s); r[3]=min(r[3],d); r[4]=max(r[4],d); r[5]=min(r[5],w.z); r[6]=max(r[6],w.z)
for k in sorted(A): r=A[k]; print('P306D',k,r[0],'s',round(r[1],2),round(r[2],2),'d',round(r[3],2),round(r[4],2),'z',round(r[5],2),round(r[6],2))
D=b.objects[1]; dm=D.matrix_world
for s in (2,4,6,8):
  for d in (2,3.5,5,7,9,10):
    w=P0+U*s+N*d; best=None
    for v in D.data.vertices:
        q=dm@v.co
        if abs(q.x-w.x)<0.6 and abs(q.y-w.y)<0.6: best=q.z if best is None else max(best,q.z)
    print('P306D deck s',s,'d',d,'xy',round(w.x,2),round(w.y,2),'z',None if best is None else round(best,2))
