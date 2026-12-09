import bpy, numpy as np
from mathutils import Vector
P={'east_dorm_459':(300,459),'east_dorm_500':(300,500),'fold_245_234':(245,234),'hole_384_604':(384,604),'east_dorm_417':(300,417)}
R=8.0
for key,(px,py) in P.items():
    print('==',key,px,py,flush=True)
    for o in bpy.data.objects:
        if o.type!='MESH' or not o.data.vertices: continue
        bb=[o.matrix_world@Vector(c) for c in o.bound_box]
        if not (min(v.x for v in bb)-R<=px<=max(v.x for v in bb)+R and min(v.y for v in bb)-R<=py<=max(v.y for v in bb)+R): continue
        me=o.data; n=len(me.vertices); co=np.empty(n*3,np.float32); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)
        M=np.array(o.matrix_world); w=co@M[:3,:3].T+M[:3,3]
        d=np.hypot(w[:,0]-px,w[:,1]-py); s=w[d<R]
        if len(s)==0: continue
        print('OBJ',repr(o.name),'hide_r',o.hide_render,'mods',[m.type for m in o.modifiers],'nv',len(s),'z',round(float(s[:,2].min()),2),round(float(np.median(s[:,2])),2),round(float(s[:,2].max()),2),flush=True)
