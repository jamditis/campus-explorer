import bpy,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
F='/workspace/nj-scenes/montclair-state/montclair_state_ws339b.blend'
with bpy.data.libraries.load(F) as (a,b):
    ns=[n for n in a.objects if n.startswith(('StudentCenter L0_low','StudentCenter L1_high','Terrain_LiDAR_DTM_1m','RZ2_SC_LiDAR','SC lettering','SC ENV'))]
    near=[n for n in a.objects if n.startswith(('RZ2','WS3','SE_SC','SC ','StudentCenter'))]
    print('N339',[x[:40] for x in near][:60])
    b.objects=ns
for o in b.objects: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update()
for o in b.objects:
    me=o.data; M=o.matrix_world; 
    if o.name.startswith('Terrain'): 
        bt=BVHTree.FromPolygons([M@v.co for v in me.vertices],[tuple(p.vertices) for p in me.polygons])
        for y in (330,332,334,335,336,338,340,344,346): 
            h=bt.ray_cast(Vector((-7.9,y,300)),Vector((0,0,-1))); print('T339 y',y,'z',round(h[0].z,2) if h[0] else None)
        continue
    mats=[m.name[:20] for m in me.materials]; print('O339',o.name[:40],M.translation,mats,len(me.polygons))
    if o.name.startswith('StudentCenter L0_low'):
        for p in me.polygons:
            v=[M@me.vertices[i].co for i in p.vertices]; c=sum(v,Vector())/len(v)
            if abs(c.x+7.9)<9 and 328<c.y<340 and abs(p.normal.z)<0.5:
                print('S339',p.index,me.materials[p.material_index].name[:14],'n',tuple(round(x,2) for x in p.normal),[tuple(round(x,2) for x in q) for q in v])
