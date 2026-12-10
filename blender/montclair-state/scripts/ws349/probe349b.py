# ws349 read-only: island N edge vs WS128 drive S edge; island E curb N end verts; visible-top object stack
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
GN=['WS110_ground_patch_S_of_y-238','Terrain_LiDAR_DTM_1m','WS113_terrain_fan_fill','WS60_terrain_edge_apron','WS129f_island']
dg=bpy.context.evaluated_depsgraph_get()
def bvh(o,ev):
    if ev:
        for m in o.modifiers: m.show_viewport=True
        dg.update(); me=o.evaluated_get(dg).to_mesh()
    else: me=o.data
    mw=o.matrix_world
    return BVHTree.FromPolygons([mw@v.co for v in me.vertices],[p.vertices for p in me.polygons if abs(p.normal.z)>0.2])
G={o.name[:22]:bvh(o,True) for o in bpy.data.objects if o.name.startswith(tuple(GN)) and o.type=='MESH'}
ob=lambda p: next(o for o in bpy.data.objects if o.name.startswith(p))
D=bvh(ob('WS128_Chapin_S_drive_mouth'),False); L=bvh(ob('WS129_Chapin_S_lot_asphalt'),False)
def hit(T,x,y):
    h=T.ray_cast(Vector((x,y,300)),Vector((0,0,-1)))[0]; return h.z if h else None
def gtop(x,y):
    best=None
    for n,t in G.items():
        z=hit(t,x,y)
        if z is not None and (best is None or z>best[1]): best=(n,z)
    return best
for x in np.arange(-238,-228.2,0.25):
    ys=[y for y in np.arange(-243,-250,-0.02) if hit(D,x,y) is not None or hit(L,x,y) is not None]
    if not ys: print('NE',round(x,2),'no pave'); continue
    ye=min(ys); dz=max(z for z in (hit(D,x,ye),hit(L,x,ye)) if z is not None)
    prof=[]
    for d in (-0.3,0.0,0.05,0.15,0.3,0.6,1.0):
        g=gtop(x,ye-d); prof.append((d,round(g[1]-dz,3) if g else None,g[0][:6] if g else None))
    print('NE',round(x,2),'paveSedge',round(ye,2),'z',round(dz,3),prof)
c=ob('WS129_Chapin_S_lot_island_E_curb'); mw=c.matrix_world
for v in sorted([mw@v.co for v in c.data.vertices],key=lambda p:-p.y)[:40]: print('IEC',round(v.x,3),round(v.y,3),round(v.z,3))
a=ob('WS129f_island_E_curb_lawn_apron'); mw=a.matrix_world
for v in sorted([mw@v.co for v in a.data.vertices],key=lambda p:-p.y)[:24]: print('IAP',round(v.x,3),round(v.y,3),round(v.z,3))
