# ws348 f348a (UNIFY #38 + same-class pokes in the Chapin S lot): evaluated lawn/fan-fill/apron ground pokes 1-6 cm through the
# WS128/WS129/WS129e asphalt (probe348a: S curb foot x -212 (+2.6 cm, the green patch in the eye render), x -199 (+1.9 cm),
# island curb N end (-228.75,-246.5) (+4.2 cm), WS128 drive mouth N edge (-227,-240.3) (+6.2 cm)). AGENTS rule 6: raise paving only.
# Cells under a WS128/WS129/WS130 curb top are skipped (the curb hides them). Lift field: need = ground_top - paving_top + 1.5 cm on a 0.1 m grid round each poke; each top vertex of the three paving
# objects gets max(need * w(d)), w = 1 inside 0.7 m, smoothstep to 0 at 2.0 m. Skirt verts (under the top) follow their top vert.
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
_GN=['WS110_ground_patch_S_of_y-238','Terrain_LiDAR_DTM_1m','WS113_terrain_fan_fill','WS129f_','WS60_terrain_edge_apron']
_PV=['WS129_Chapin_S_lot_asphalt','WS129e_Chapin_S_lot_E_part','WS128_Chapin_S_drive_mouth']
_dg=bpy.context.evaluated_depsgraph_get()
def _bvh(o,ev):
    flips=[]
    if ev:
        for m in o.modifiers:
            if not m.show_viewport: m.show_viewport=True; flips.append(m)
        _dg.update(); me=o.evaluated_get(_dg).to_mesh()
    else: me=o.data
    mw=o.matrix_world
    t=BVHTree.FromPolygons([mw@v.co for v in me.vertices],[p.vertices for p in me.polygons if abs(p.normal.z)>0.2])
    if ev:
        o.evaluated_get(_dg).to_mesh_clear()
        for m in flips: m.show_viewport=False
    return t
_G=[_bvh(o,True) for o in bpy.data.objects if o.type=='MESH' and o.name.startswith(tuple(_GN))]
_dg.update()
_PO=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith(tuple(_PV))]
assert len(_PO)==3 and len(_G)==6, (len(_PO),len(_G))
_P=[_bvh(o,False) for o in _PO]
_C=[_bvh(o,False) for o in bpy.data.objects if o.type=='MESH' and o.name.startswith(('WS128','WS129','WS130')) and 'curb' in o.name.lower() and 'apron' not in o.name.lower()]
print('F348A curb covers',len(_C),flush=True)
def _top(T,x,y):
    h=T.ray_cast(Vector((x,y,300)),Vector((0,0,-1)))[0]; return h.z if h else None
need=[]
for x in np.arange(-229.0,-189.0,0.1):
    for y in np.arange(-263.0,-239.5,0.1):
        pz=[z for z in (_top(t,x,y) for t in _P) if z is not None]
        if not pz: continue
        if x<-228.3 and y>-247.6: continue  # island N tip: lawn is right there; f348c gives the curb its full height instead
        pz=max(pz); gz=max([z for z in (_top(t,x,y) for t in _G) if z is not None] or [-1e9])
        cz=max([z for z in (_top(t,x,y) for t in _C) if z is not None] or [-1e9])
        if cz>=gz: continue  # a curb covers the poke
        n=gz-pz+0.015
        if n>0.008: need.append((x,y,n))
need=np.array(need); [print('F348A need',tuple(round(float(v),3) for v in r)) for r in sorted(need.tolist(),key=lambda r:-r[2])[:12]]
import collections; print('F348A clusters',collections.Counter((int(r[0]//2)*2,int(r[1]//2)*2) for r in need.tolist()).most_common(10))
print('F348A need cells',len(need),'max',round(float(need[:,2].max()),3) if len(need) else 0,flush=True)
tot=0
for o in _PO:
    me=o.data; mw=o.matrix_world
    topv=set(i for p in me.polygons if p.normal.z>0.5 for i in p.vertices)
    lift=np.zeros(len(me.vertices))
    for i in topv:
        c=mw@me.vertices[i].co
        if not len(need): break
        d=np.hypot(need[:,0]-c.x,need[:,1]-c.y); m=d<2.0
        if not m.any(): continue
        t=np.clip((d[m]-0.7)/1.3,0,1); w=1-t*t*(3-2*t)
        lift[i]=float((need[m,2]*w).max())
    # skirt / under verts: follow the nearest top vert at the same xy
    TV=np.array([tuple(me.vertices[i].co) for i in sorted(topv)]); TI=np.array(sorted(topv))
    for v in me.vertices:
        if v.index in topv: continue
        d=np.hypot(TV[:,0]-v.co.x,TV[:,1]-v.co.y); k=int(d.argmin())
        if d[k]<0.01: lift[v.index]=lift[TI[k]]
    n=int((lift>0.0005).sum()); tot+=n
    for v in me.vertices:
        if lift[v.index]>0: v.co.z+=lift[v.index]
    me.update()
    print('F348A',o.name[:50],'verts lifted',n,'max',round(float(lift.max()),3),flush=True)
# re-check
_P=[_bvh(o,False) for o in _PO]; bad=0
for x,y,_n in need:
    pz=max([z for z in (_top(t,x,y) for t in _P) if z is not None]); gz=max([z for z in (_top(t,x,y) for t in _G) if z is not None] or [-1e9])
    if gz>pz-0.003: bad+=1
print('F348A after: need cells still within 3 mm',bad,'of',len(need),flush=True)
