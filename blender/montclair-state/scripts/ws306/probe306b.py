# ws306 probe B (no save): Kasser step treads (Kasser_step_concrete_cm, up-facing) by height; rails; deck heights near the front
import bpy, collections
MAIN='/workspace/nj-scenes/montclair-state/montclair_state.blend'
with bpy.data.libraries.load(MAIN) as (a,b): b.objects=['Alexander Kasser Theater roof (LiDAR)']
o=b.objects[0]; m=o.matrix_world; me=o.data
idx={s.name:i for i,s in enumerate(o.material_slots)}
T=collections.defaultdict(lambda:[0,1e9,-1e9,1e9,-1e9])
for p in me.polygons:
    mat=o.material_slots[p.material_index].name
    c=m@p.center
    if not(-205<c.x<-165 and -70<c.y<-48): continue
    if mat in('Kasser_step_concrete_cm','Arcade_concrete_floor_ck') and p.normal.z>0.9:
        k=(mat[:6],round(c.z,2)); r=T[k]; r[0]+=1
        for v in p.vertices:
            w=m@me.vertices[v].co; r[1]=min(r[1],w.x); r[2]=max(r[2],w.x); r[3]=min(r[3],w.y); r[4]=max(r[4],w.y)
for k in sorted(T): r=T[k]; print('P306B tread',k,r[0],'x',round(r[1],2),round(r[2],2),'y',round(r[3],2),round(r[4],2))
R=[m@me.vertices[v].co for p in me.polygons if o.material_slots[p.material_index].name=='Arcade_rail_maroon_ck' for v in p.vertices]
import math
bins=collections.Counter((round(w.x),round(w.y)) for w in R if -205<w.x<-165 and -70<w.y<-48)
print('P306B rails xy cells',sorted(bins.items())[:200])
