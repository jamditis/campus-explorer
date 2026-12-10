# ws348 read-only: evaluated ground vs WS129/WS129e lot asphalt top on a 0.25 m grid (poke-through finder).
import bpy, numpy as np, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
GN=['WS110_ground_patch_S_of_y-238','Terrain_LiDAR_DTM_1m','WS113_terrain_fan_fill','WS129f_','WS60_terrain_edge_apron']
PAVE=['WS129_Chapin_S_lot_asphalt','WS129e_Chapin_S_lot_E_part','WS128_Chapin_S_drive_mouth']
dg=bpy.context.evaluated_depsgraph_get()
def bvh(o,ev):
    if ev:
        for m in o.modifiers: m.show_viewport=True
        dg.update(); oe=o.evaluated_get(dg); me=oe.to_mesh()
    else: me=o.data
    mw=o.matrix_world
    t=BVHTree.FromPolygons([mw@v.co for v in me.vertices],[p.vertices for p in me.polygons if abs(p.normal.z)>0.2]); return t
G={o.name:bvh(o,True) for o in bpy.data.objects if o.name.startswith(tuple(GN)) and o.type=='MESH'}
P={o.name:bvh(o,False) for o in bpy.data.objects if o.name.startswith(tuple(PAVE)) and o.type=='MESH'}
print('ground',list(G)); print('pave',list(P))
X0,X1,Y0,Y1=[float(v) for v in os.environ.get('BOX','-229,-189,-263,-240').split(',')]
def top(T,x,y):
    h=T.ray_cast(Vector((x,y,300)),Vector((0,0,-1)))[0]; return h.z if h else None
out=[]
for x in np.arange(X0,X1,0.25):
    for y in np.arange(Y0,Y1,0.25):
        pz=[top(t,x,y) for t in P.values()]; pz=[z for z in pz if z is not None]
        if not pz: continue
        pz=max(pz); best=None
        for n,t in G.items():
            z=top(t,x,y)
            if z is not None and z>pz-0.005 and (best is None or z>best[1]): best=(n[:30],z)
        if best: out.append((round(x,2),round(y,2),round(best[1]-pz,3),best[0]))
print('POKE cells',len(out))
for r in sorted(out,key=lambda r:-r[2])[:60]: print('POKE',r)
