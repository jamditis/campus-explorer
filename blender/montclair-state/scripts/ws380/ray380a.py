import bpy, os
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['FILE'])
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
cx,cy,cz,tx,ty,tz,fl=36.09,258.27,166.0,29.63,238.19,155.5,40
C=Vector((cx,cy,cz)); q=(Vector((tx,ty,tz))-C).to_track_quat('-Z','Y')
sc=bpy.context.scene; dg=bpy.context.evaluated_depsgraph_get()
for y in range(282,306,3):
    row=[]
    for x in range(380,650,10):
        d=q@Vector((((x+0.5)/704-0.5)*36/fl, (0.5-(y+0.5)/396)*36*396/704/fl, -1)).normalized()
        st=C; out='-'
        for _ in range(6):
            hit,loc,n,i,ob,m=sc.ray_cast(dg,st,d)
            if not hit: break
            if ob.hide_render or ob.name.startswith(('Context_skirt','BD_farfield')): st=loc+d*0.01; continue
            u,v,z=uvz(loc); out='%s(%.2f,%.2f,%.2f)'%(ob.name[:22],u,v,z); break
        row.append('%d:%s'%(x,out))
    print('Y%d '%y+' | '.join(row),flush=True)
for o in bpy.data.objects:
    if o.name.startswith(('WS377','WS378','WS379','WS370','WS375','WS374')) and o.type=='MESH':
        ws=[o.matrix_world@v.co for v in o.data.vertices]
        if not ws: continue
        uu=[uvz(p) for p in ws]
        print('OBJ',o.name,len(o.data.polygons),'u %.2f..%.2f v %.2f..%.2f z %.2f..%.2f'%(min(a[0] for a in uu),max(a[0] for a in uu),min(a[1] for a in uu),max(a[1] for a in uu),min(a[2] for a in uu),max(a[2] for a in uu)),[s.material.name if s.material else None for s in o.material_slots][:4],flush=True)
