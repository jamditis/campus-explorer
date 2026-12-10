# ws350 read-only: holes in WS128 drive / overlapping paving over x -240..-228, y -246.6..-243.5 (vertical rays), and what lies under
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
P=('WS128_','WS129_Chapin_S_lot_asphalt','WS112_','WS111_','WS349_','WS129f_','WS110_ground_patch_S','WS113_terrain_fan')
dg=bpy.context.evaluated_depsgraph_get()
T={}
for o in bpy.data.objects:
    if o.type!='MESH' or not o.name.startswith(P) or o.hide_render: continue
    fl=[]
    for m in o.modifiers:
        if not m.show_viewport: m.show_viewport=True; fl.append(m)
    dg.update(); me=o.evaluated_get(dg).to_mesh(); mw=o.matrix_world
    T[o.name[:40]]=BVHTree.FromPolygons([mw@v.co for v in me.vertices],[p.vertices for p in me.polygons])
    o.evaluated_get(dg).to_mesh_clear()
    for m in fl: m.show_viewport=False
print('OBJS',list(T))
for y in np.arange(-246.6,-243.4,0.1):
    row=[]
    for x in np.arange(-240,-227.9,0.5):
        tops=[]
        for n,t in T.items():
            h=t.ray_cast(Vector((x,y,200)),Vector((0,0,-1)))
            if h[0]: tops.append((h[0].z,n[:6]))
        tops.sort(reverse=True)
        row.append(f"{x:.1f}:{tops[0][1]}{tops[0][0]:.2f}" if tops else f"{x:.1f}:NONE")
    print('ROW',round(y,2),' '.join(row))
