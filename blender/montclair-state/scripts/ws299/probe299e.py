import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
SRC='/workspace/nj-scenes/montclair-state/montclair_state_ws299c.blend'
with bpy.data.libraries.load(SRC, link=False) as (fr,to): to.objects=['WS73_curb_back_lawn_verge_UNVERIFIED','COLE_plaza_deck_bs']
W,D=to.objects
for o in (W,D): bpy.context.scene.collection.objects.link(o)
dg=bpy.context.evaluated_depsgraph_get(); bv=BVHTree.FromObject(D,dg); dm=D.matrix_world; di=dm.inverted()
def dz(x,y):
    h=bv.ray_cast(di@Vector((x,y,200)),Vector((0,0,-1))); return (dm@h[0]).z if h[0] else None
m=W.matrix_world; me=W.data
print('W',len(me.vertices),len(me.polygons),[x.name for x in me.materials],'mods',[x.type for x in W.modifiers])
bb=[m@Vector(k) for k in W.bound_box]; print('WBB',min(v.x for v in bb),max(v.x for v in bb),min(v.y for v in bb),max(v.y for v in bb))
over=[]
for v in me.vertices:
    w=m@v.co; z=dz(w.x,w.y)
    if z is not None: over.append((round(w.x,2),round(w.y,2),round(w.z,3),round(w.z-z,3)))
print('WOVER',len(over),sorted(over,key=lambda t:(t[1],t[0]))[:80])
