import bpy, math, numpy as np
from mathutils import Vector
from collections import Counter
OB=bpy.data.objects
def tree(m):
    if not m or not m.use_nodes: return 'nonodes'
    out=[]
    for n in m.node_tree.nodes:
        s=n.type
        if n.type=='BSDF_PRINCIPLED':
            bc=n.inputs['Base Color']; s+=' bc=%s linked=%s rough=%.2f'%(tuple(round(x,3) for x in bc.default_value),bc.is_linked,n.inputs['Roughness'].default_value)
        if n.type=='RGB': s+=' %s'%(tuple(round(x,3) for x in n.outputs[0].default_value),)
        if n.type=='VALTORGB': s+=' '+str([(round(e.position,2),tuple(round(x,3) for x in e.color)) for e in n.color_ramp.elements])
        out.append(s)
    return out
for n in ['WS330_Cole_east_block_wall_pebble_strip_UNVERIFIED','WS339_Cole_court_low_plants_rows_UNVERIFIED','WS339_Cole_addition_E_service_panel_UNVERIFIED','WS339_Cole_addition_E_plinth_UNVERIFIED']:
    o=OB[n]; me=o.data; bb=[o.matrix_world@Vector(c) for c in o.bound_box]
    print('OBJ',n,'v',len(me.vertices),'f',len(me.polygons),'mods',[(m.type,m.name) for m in o.modifiers],'bb',[round(min(p.x for p in bb),2),round(min(p.y for p in bb),2),round(min(p.z for p in bb),2),round(max(p.x for p in bb),2),round(max(p.y for p in bb),2),round(max(p.z for p in bb),2)],flush=True)
    for m in me.materials: print('  MAT',m.name if m else None, tree(m),flush=True)
o=OB['WS330_Cole_east_block_wall_pebble_strip_UNVERIFIED']
Wn=Vector((0.9733,-0.2303)); W0=Vector((-96.94,-79.7)); tt=Vector((0.2303,0.9733))
for v in o.data.vertices:
    c=o.matrix_world@v.co; d=c.to_2d()-W0
    s=d.dot(tt); oo=d.dot(Wn)
    if -4<s<4 and oo>-0.5: print('PB',round(s,2),round(oo,2),round(c.z,3))
for n in [x.name for x in OB if x.name.startswith('WF_east_dorm')]+['WS230_NE_east_gap_fill_3DEP_UNVERIFIED']:
    o=OB[n]
    if o.type!='MESH': continue
    co=np.array([o.matrix_world@v.co for v in o.data.vertices])
    for (px,py) in ((293.7,403.2),(301.6,418.4)):
        m=(abs(co[:,0]-px)<3.1)&(abs(co[:,1]-py)<3.1)
        for v in sorted(co[m].tolist(),key=lambda t:(t[1],t[0])): print('GV',n[:20],px,py,[round(x,2) for x in v])
# ray pick at the ws343 close-up camera
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
C=Vector((-92.93,-82.29,134.4)); T=Vector((-97.31,-81.26,133.7)); fov=2*math.atan(18/35); W,H=704,396
f=(T-C).normalized(); r=f.cross(Vector((0,0,1))).normalized(); u=r.cross(f); th=math.tan(fov/2)
cnt=Counter(); ex={}
for py_ in range(0,30,3):
    for px in range(340,560,6):
        x=(2*(px+0.5)/W-1)*th; y=(1-2*(py_+0.5)/H)*th*H/W
        d=(f+r*x+u*y).normalized()
        hit,loc,nrm,fi,ob,_=sc.ray_cast(dg,C,d)
        if hit:
            k=ob.name[:70]+' f%d m%s'%(fi, ob.data.polygons[fi].material_index if ob.type=='MESH' and fi<len(ob.data.polygons) else '?'); cnt[k]+=1; ex.setdefault(k,[]).append((px,py_,tuple(round(c,3) for c in loc)))
for k,n in cnt.most_common(): print('HIT',n,k,ex[k][:3])
