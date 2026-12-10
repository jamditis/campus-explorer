# ws349 read-only: WS129f apron boundary verts vs evaluated ground below/outside; S curb W end vs ground; island N edge vs drive.
import bpy, bmesh, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
GN=['WS110_ground_patch_S_of_y-238','Terrain_LiDAR_DTM_1m','WS113_terrain_fan_fill','WS60_terrain_edge_apron']
dg=bpy.context.evaluated_depsgraph_get()
def bvh(o,ev):
    if ev:
        for m in o.modifiers: m.show_viewport=True
        dg.update(); me=o.evaluated_get(dg).to_mesh()
    else: me=o.data
    mw=o.matrix_world
    return BVHTree.FromPolygons([mw@v.co for v in me.vertices],[p.vertices for p in me.polygons if abs(p.normal.z)>0.2])
G={o.name[:24]:bvh(o,True) for o in bpy.data.objects if o.name.startswith(tuple(GN)) and o.type=='MESH'}
ob=lambda p: next(o for o in bpy.data.objects if o.name.startswith(p))
def gtop(x,y):
    best=None
    for n,t in G.items():
        h=t.ray_cast(Vector((x,y,300)),Vector((0,0,-1)))[0]
        if h and (best is None or h.z>best[1]): best=(n,h.z)
    return best
for nm in ('WS129f_lot_S_curb_lawn_apron','WS129f_island_E_curb_lawn_apron'):
    o=ob(nm); mw=o.matrix_world; bm=bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    bv=set()
    for e in bm.edges:
        if e.is_boundary: bv.update(v.index for v in e.verts)
    c=sum((mw@v.co for v in bm.verts),Vector())/len(bm.verts)
    print('APRON',o.name,'verts',len(bm.verts),'boundary',len(bv),'faces',len(bm.faces))
    rows=[]
    for i in bv:
        p=mw@bm.verts[i].co
        if p.x<-229.5+0 and nm.startswith('WS129f_lot'): pass
        g=gtop(p.x,p.y)
        rows.append((round(p.x,2),round(p.y,2),round(p.z,3),round(p.z-g[1],3) if g else None,g[0] if g else None))
    rows.sort()
    for r in rows: print('BV',nm[:14],r)
    bm.free()
cS=ob('WS129_Chapin_S_lot_S_curb'); mw=cS.matrix_world
V=[mw@v.co for v in cS.data.vertices]
for p in sorted(V,key=lambda p:p.x)[:24]:
    g=gtop(p.x,p.y); print('SCURB',round(p.x,3),round(p.y,3),round(p.z,3),'gnd',round(g[1],3) if g else None, g[0] if g else None)
dr=ob('WS128_Chapin_S_drive_mouth'); T=bvh(dr,False)
for x in np.arange(-236,-228.4,0.5):
    # find drive S edge: scan y south from -244
    ys=[y for y in np.arange(-244,-249,0.05) if T.ray_cast(Vector((x,y,300)),Vector((0,0,-1)))[0]]
    if not ys: print('NEDGE',x,'no drive'); continue
    ye=min(ys); dz=T.ray_cast(Vector((x,ye,300)),Vector((0,0,-1)))[0].z
    prof=[(round(d,2),round(gtop(x,ye-d)[1]-dz,3)) for d in (0.05,0.2,0.4,0.7,1.0,1.5)]
    print('NEDGE x',round(x,2),'drive S edge y',round(ye,2),'drive z',round(dz,3),'ground-drive at d south',prof)
