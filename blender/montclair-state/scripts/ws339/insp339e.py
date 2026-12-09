import bpy,re
from mathutils import Vector
F='/workspace/nj-scenes/montclair-state/montclair_state.blend'
with bpy.data.libraries.load(F) as (a,b):
    b.objects=['WS3_Cole_plaza_paving_20261109','WS10_Cole_to_Morehead_walk_brick_edging_20261109','WS9_Cole_walk_brick_edging_toward_Morehead_20261109','WS13_Cole_SW_bridge_brick_edging_UNVERIFIED','WS5_Cole_plaza_circle_quatrefoil_20261109']
for o in b.objects: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update()
for o in b.objects:
    M=o.matrix_world; vs=[M@v.co for v in o.data.vertices]
    sel=[v for v in vs if -100<v.x<-82 and -80<v.y<-56]
    print('E339',o.name[:40],len(vs),len(sel),'bb',[round(min(getattr(v,k) for v in vs),1) for k in 'xy'],[round(max(getattr(v,k) for v in vs),1) for k in 'xy'])
    # coarse 1m grid of selected verts
    pts=sorted(set((round(v.x),round(v.y)) for v in sel)); print('E339pts',o.name[:20],pts[:150])
