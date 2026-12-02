# ws297b: after f297a, any DTM vertex in the regraded box that stands within 4 cm of (or above) the deck goes 8 cm under the deck (BVH ray down on COLE_plaza_deck_bs). Then report evaluated terrain and any other visible mesh poking through the deck.
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
dg=bpy.context.evaluated_depsgraph_get()
D=bpy.data.objects['COLE_plaza_deck_bs']; bv=BVHTree.FromObject(D,dg)  # deck has no modifiers; object space
dm=D.matrix_world; di=dm.inverted()
def deckz(x,y):
    p=di@Vector((x,y,200.0)); h=bv.ray_cast(p,(di.to_3x3()@Vector((0,0,-1))).normalized())
    return (dm@h[0]).z if h[0] else None
BOX=(-199,-175,-71.5,-60.6)
inb=lambda w: BOX[0]<w.x<BOX[1] and BOX[2]<w.y<BOX[3]
T=bpy.data.objects['Terrain_LiDAR_DTM_1m']; tm=T.matrix_world; ti=tm.inverted(); c=0
for v in T.data.vertices:
    w=tm@v.co
    if inb(w):
        z=deckz(w.x,w.y)
        if z is not None and w.z>z-0.04:
            w2=w.copy(); w2.z=z-0.08; v.co=ti@w2; c+=1
T.data.update(); print('F297B terrain clamped',c)
dg=bpy.context.evaluated_depsgraph_get()
for ob in bpy.data.objects:
    if ob.type!='MESH' or ob.hide_render or ob is D: continue
    bb=[ob.matrix_world@Vector(k) for k in ob.bound_box]
    if max(b.x for b in bb)<BOX[0] or min(b.x for b in bb)>BOX[1] or max(b.y for b in bb)<BOX[2] or min(b.y for b in bb)>BOX[3]: continue
    if min(b.z for b in bb)>128.2+3: continue
    e=ob.evaluated_get(dg); me=e.to_mesh(); m=ob.matrix_world; n=0; tot=0
    for v in me.vertices:
        w=m@v.co
        if inb(w):
            tot+=1; z=deckz(w.x,w.y)
            if z is not None and z-0.30<w.z<z-0.005: pass
            if z is not None and abs(w.z-z)<0.25 and w.z>z+0.005 and ('terrain' in ob.name.lower() or 'grass' in ob.name.lower() or 'lawn' in ob.name.lower() or 'patch' in ob.name.lower()): n+=1
    e.to_mesh_clear()
    if n: print('F297B POKE',ob.name,n,'of',tot)
bpy.ops.wm.save_as_mainfile(filepath='/workspace/nj-scenes/montclair-state/montclair_state_ws297b.blend', compress=True, copy=True); print('F297B SAVED')
