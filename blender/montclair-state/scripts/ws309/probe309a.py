# ws309 probe A: list objects (names only first), append Kasser-ish ones, print bboxes + material area in front region
import bpy, json, re
from mathutils import Vector
MAIN='/workspace/nj-scenes/montclair-state/montclair_state.blend'
with bpy.data.libraries.load(MAIN) as (a,b):
    allnames=list(a.objects)
    names=[n for n in allnames if re.search(r'(?i)kasser|porch|arcade|portico|WS30[6-8]|alexander|tower',n)]
    b.objects=names
print('P309 n',len(names))
for o in b.objects:
    if o is None: continue
    if o.type!='MESH':
        print('P309O',o.type,o.name); continue
    vs=[o.matrix_world@Vector(c) for c in o.bound_box]
    xs=[v.x for v in vs]; ys=[v.y for v in vs]; zs=[v.z for v in vs]
    mats={}
    m=o.matrix_world
    for p in o.data.polygons:
        c=m@p.center
        if -215<c.x<-160 and -66<c.y<-35:
            k=o.material_slots[p.material_index].name if o.material_slots else '-'
            e=mats.setdefault(k,[0,1e9,-1e9,1e9,-1e9,-1e9]); e[0]+=p.area
            e[1]=min(e[1],c.x);e[2]=max(e[2],c.x);e[3]=min(e[3],c.y);e[4]=max(e[4],c.y);e[5]=max(e[5],c.z)
    print('P309O',o.name[:70],len(o.data.polygons),[round(min(xs),1),round(max(xs),1),round(min(ys),1),round(max(ys),1),round(min(zs),1),round(max(zs),1)])
    for k,e in sorted(mats.items(),key=lambda kv:-kv[1][0])[:12]:
        print('   M',k[:40],round(e[0],1),'x',round(e[1],1),round(e[2],1),'y',round(e[3],1),round(e[4],1),'ztop',round(e[5],1))
