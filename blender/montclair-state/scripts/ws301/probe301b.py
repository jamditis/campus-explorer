# ws301 probe B: with the ws296 (unclamped) terrain restored in memory, measure evaluated terrain against the TOP visible surface
# of deck + Kasser stair (ray down on the union, excluding terrain). Lists pokes outside / inside the flight. No save.
import bpy, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
MAIN='/workspace/nj-scenes/montclair-state/montclair_state.blend'
names=['Terrain_LiDAR_DTM_1m','COLE_plaza_deck_bs','Alexander Kasser Theater roof (LiDAR)','WS40_Cole_deck_cut_fascia_concrete_UNVERIFIED','COLE_plaza_edge_bs']
with bpy.data.libraries.load(MAIN) as (a,b): b.objects=[n for n in names if n in a.objects]
for o in b.objects: bpy.context.scene.collection.objects.link(o)
print('P301B have',[o.name for o in b.objects])
T=bpy.data.objects['Terrain_LiDAR_DTM_1m']
with bpy.data.libraries.load('/workspace/nj-scenes/montclair-state/montclair_state_ws296.blend') as (a,b2): b2.meshes=[T.data.name]
for v,v0 in zip(T.data.vertices,b2.meshes[0].vertices): v.co=v0.co.copy()
T.data.update()
dg=bpy.context.evaluated_depsgraph_get()
trees=[]
for o in b.objects:
    if o is T: continue
    trees.append((o.name,BVHTree.FromObject(o,dg),o.matrix_world))
def topz(x,y):
    best=None
    for n,bv,m in trees:
        mi=m.inverted(); p=mi@Vector((x,y,300.0)); h=bv.ray_cast(p,(mi.to_3x3()@Vector((0,0,-1))).normalized())
        if h[0]:
            z=(m@h[0]).z
            if best is None or z>best[0]: best=(z,n,h[2])
    return best
BOX=(-203,-160,-102,-58)
e=T.evaluated_get(dg); me=e.to_mesh(); m=T.matrix_world; res=[]
for v in me.vertices:
    w=m@v.co
    if BOX[0]<w.x<BOX[1] and BOX[2]<w.y<BOX[3]:
        t=topz(w.x,w.y)
        if t and t[0]<w.z+3: res.append((round(w.x,2),round(w.y,2),round(w.z-t[0],3),round(t[0],3),t[1][:20]))
e.to_mesh_clear()
pk=[r for r in res if r[2]>-0.005]; pk.sort(key=lambda r:(r[4],-r[2]))
print('P301B verts',len(res),'pokes',len(pk))
from collections import Counter
print('P301B by top object',Counter(r[4] for r in pk))
for r in pk: print('P301B POKE',r)
json.dump(res,open('/workspace/nj-scenes/montclair-state/scripts/ws301/probe301b.json','w'))
