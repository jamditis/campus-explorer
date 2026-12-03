# ws301 probe A: restore Terrain_LiDAR_DTM_1m vertices from the pre-ws297 file (ws296 = model-20261202) in memory only,
# evaluate (all GN modifiers on) and measure evaluated terrain minus COLE_plaza_deck_bs z over the whole deck. No save.
import bpy, json
MAIN='/workspace/nj-scenes/montclair-state/montclair_state.blend'
with bpy.data.libraries.load(MAIN) as (a,b): b.objects=['Terrain_LiDAR_DTM_1m','COLE_plaza_deck_bs']
for o in b.objects: bpy.context.scene.collection.objects.link(o)
from mathutils import Vector
from mathutils.bvhtree import BVHTree
T=bpy.data.objects['Terrain_LiDAR_DTM_1m']; D=bpy.data.objects['COLE_plaza_deck_bs']
print('P301 T mods',[(m.name,m.type,m.show_viewport,m.show_render) for m in T.modifiers])
print('P301 D mods',[(m.name,m.type) for m in D.modifiers], 'Dverts',len(D.data.vertices))
src='/workspace/nj-scenes/montclair-state/montclair_state_ws296.blend'
nm=T.data.name
with bpy.data.libraries.load(src) as (a,b): b.meshes=[nm]
M0=b.meshes[0]; print('P301 loaded',M0.name,len(M0.vertices),len(T.data.vertices))
dg=bpy.context.evaluated_depsgraph_get()
bv=BVHTree.FromObject(D,dg); dm=D.matrix_world; di=dm.inverted()
def deckz(x,y):
    p=di@Vector((x,y,300.0)); h=bv.ray_cast(p,(di.to_3x3()@Vector((0,0,-1))).normalized())
    return (dm@h[0]).z if h[0] else None
BOX=(-203,-160,-102,-58)
def evalterr():
    dg=bpy.context.evaluated_depsgraph_get(); e=T.evaluated_get(dg); me=e.to_mesh(); m=T.matrix_world; out=[]
    for v in me.vertices:
        w=m@v.co
        if BOX[0]<w.x<BOX[1] and BOX[2]<w.y<BOX[3]: out.append((w.x,w.y,w.z))
    e.to_mesh_clear(); return out
def rep(tag,pts):
    res=[]
    for x,y,z in pts:
        dz=deckz(x,y)
        if dz is None: continue
        res.append((round(x,2),round(y,2),round(z-dz,3),round(dz,3),round(z,3)))
    pk=[r for r in res if r[2]>-0.005]
    print('P301',tag,'under-deck verts',len(res),'pokes(>-5mm)',len(pk),'max',max([r[2] for r in res]) if res else None)
    return res
r1=rep('CLAMPED(ws299d)',evalterr())
same=len(M0.vertices)==len(T.data.vertices); print('P301 sametopo',same)
mw=T.matrix_world; nd=0; mx=0
if same:
    for v,v0 in zip(T.data.vertices,M0.vertices):
        d=(v.co-v0.co).length
        if d>1e-5: nd+=1; mx=max(mx,d); v.co=v0.co.copy()
    T.data.update()
print('P301 restored verts',nd,'maxdelta',round(mx,3))
r2=rep('UNCLAMPED(ws296 terrain)',evalterr())
pk=[r for r in r2 if r[2]>-0.005]; pk.sort(key=lambda r:-r[2])
print('P301 top pokes',pk[:40])
json.dump({'clamped':r1,'unclamped':r2},open('/workspace/nj-scenes/montclair-state/scripts/ws301/probe301a.json','w'))
