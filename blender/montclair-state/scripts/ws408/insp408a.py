# ws408 inspect (no save): Dickson walls faces and parapet parts near the wing's east step line (x = S0 + 0.07 y, S0 -169.418)
import bpy, os
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
K=0.07; S0=-169.418
o=bpy.data.objects['Dickson Hall walls']; me=o.data; mw=o.matrix_world
for p in me.polygons:
    vs=[mw@me.vertices[i].co for i in p.vertices]; c=sum(vs,Vector())/len(vs)
    if abs(c.x-K*c.y-S0)<2.0 and 77<c.y<161 and max(v.z for v in vs)>145.2:
        print('I408 w c %.2f %.2f s-S0 %.2f z %.2f..%.2f n %.2f %.2f A %.2f'%(c.x,c.y,c.x-K*c.y-S0,min(v.z for v in vs),max(v.z for v in vs),p.normal.x,p.normal.y,p.area))
for nm in ['PY_Dickson_wing_parapet_raise_UNVERIFIED','PY_Dickson_wing_parapet_coping_UNVERIFIED','PY_Dickson_wing_parapet_back_roofstrip_UNVERIFIED','PX_Dickson_wing_parapet_infill_UNVERIFIED','el coping strips Dickson Hall (generic, UNVERIFIED profile)','PZ_Dickson_wing_coping_drip_stain_UNVERIFIED']:
    o=bpy.data.objects[nm]; me=o.data; mw=o.matrix_world
    P=[mw@v.co for v in me.vertices]
    W=[p for p in P if 100<p.y<140 and p.x-K*p.y<-180]
    E=[p for p in P if 100<p.y<140 and abs(p.x-K*p.y-S0)<2.0]
    def st(L): 
        if not L: return 'none'
        ss=sorted(set(round(p.x-K*p.y,2) for p in L)); zz=sorted(set(round(p.z,2) for p in L))
        return 's %s z %s'%(ss[:12],zz[:12])
    print('I408',nm[:40],'mats',[m.name for m in me.materials],'W',st(W),flush=True)
    print('I408',nm[:40],'E',st(E),flush=True)
