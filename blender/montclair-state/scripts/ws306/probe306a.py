# ws306 probe A (appended objects only, no save): what the model has at the Kasser front (x -200..-170, y -64..-50)
import bpy, json, collections
MAIN='/workspace/nj-scenes/montclair-state/montclair_state.blend'
B=json.load(open('/workspace/nj-scenes/montclair-state/scripts/ws205/bbox205.json'))
names=[n for n,v in B.items() if v[0]=='MESH' and v[3]>-200 and v[2]<-170 and v[5]>-64 and v[4]<-50 and (v[3]-v[2])<120]
with bpy.data.libraries.load(MAIN) as (a,b): b.objects=[n for n in names if n in a.objects]
for o in b.objects:
    if o is None: continue
    m=o.matrix_world; me=o.data
    if not hasattr(me,'polygons'): continue
    agg=collections.defaultdict(lambda:[0,1e9,-1e9,1e9,-1e9,1e9,-1e9])
    for p in me.polygons:
        c=m@p.center
        if -200<c.x<-170 and -64<c.y<-50:
            mat=o.material_slots[p.material_index].name if o.material_slots else '-'
            r=agg[mat]; r[0]+=1; r[1]=min(r[1],c.x); r[2]=max(r[2],c.x); r[3]=min(r[3],c.y); r[4]=max(r[4],c.y); r[5]=min(r[5],c.z); r[6]=max(r[6],c.z)
    for k,r in agg.items(): print('P306A',o.name[:60],'|',k[:40],r[0],[round(v,1) for v in r[1:]])
