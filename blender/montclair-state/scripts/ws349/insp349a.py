# ws349 read-only: objects with verts in the Chapin S lot SW corner / island N edge box
import bpy, numpy as np
X0,X1,Y0,Y1=-236,-220,-260,-244
for o in bpy.data.objects:
    if o.type!='MESH' or not o.data.vertices: continue
    mw=o.matrix_world
    V=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',V); V=V.reshape(-1,3)
    M=np.array(mw); V=V@M[:3,:3].T+M[:3,3]
    m=(V[:,0]>X0)&(V[:,0]<X1)&(V[:,1]>Y0)&(V[:,1]<Y1)
    if m.sum()==0: continue
    W=V[m]
    print('OBJ',o.name,'n_in',int(m.sum()),'of',len(V),'bb',np.round(W.min(0),2).tolist(),np.round(W.max(0),2).tolist(),'mods',[m_.type for m_ in o.modifiers],'mats',[s.material.name if s.material else None for s in o.material_slots][:3],'hide',o.hide_render)
