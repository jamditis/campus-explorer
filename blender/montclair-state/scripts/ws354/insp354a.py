# ws354 probe: CCIS E face N of v 23.6 and the corner: windows (z<142.5) and ground per v, plus plinth/base objects
import bpy
# terrain GN modifiers are off under lowload328.py: switch on the ground objects' modifiers before ray casts so rays hit the evaluated ground
for _o in bpy.data.objects:
    if _o.type=='MESH' and _o.name.startswith(('WS110_ground_patch_S_of_y-238','Terrain_LiDAR_DTM_1m','WS113_terrain_fan_fill','WS60_terrain_edge_apron','Context_skirt_3DEP')):
        for _m in _o.modifiers: _m.show_viewport=True
bpy.context.view_layer.update()
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def P(u,v,z): return O+U*u+V*v+Vector((0,0,z))
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
for v in range(20,70,2):
    hits=[]; org=P(17.35,v,160.0)
    for k in range(3):
        ok,loc,n,i,ob,_=sc.ray_cast(dg,org,Vector((0,0,-1)))
        if not ok: break
        hits.append('%s:%.2f'%(ob.name[:24],loc.z)); org=loc-Vector((0,0,0.002))
    print('G v=%d'%v,hits)
# horizontal rays toward the face (-U direction? face normal +U) at z 139.0 along v, from u=22
for v in range(20,70,2):
    out=[]
    for z in (138.7,139.2,140.2):
        ok,loc,n,i,ob,_=sc.ray_cast(dg,P(24,v,z),-U)
        out.append('%.2f:%s'%((loc-O).dot(U),ob.name[:22]) if ok else '-')
    print('H v=%d'%v,out)
for o in bpy.data.objects:
    if o.type!='MESH' or not any(s in o.name for s in ('win','Win','glass','door','Door','sill','plinth','base','CCIS')): continue
    mw=o.matrix_world; mn=[1e9]*2; mx=[-1e9]*2; zs=[1e9,-1e9]; n=0
    for p in o.data.polygons:
        c=mw@p.center; d=c-O; u=d.dot(U); vv=d.dot(V)
        if 15.5<u<19 and 22<vv<70 and 136<c.z<143:
            n+=1; zs=[min(zs[0],c.z),max(zs[1],c.z)]; mn=[min(mn[0],vv),min(mn[1],c.z)]; mx=[max(mx[0],vv),max(mx[1],c.z)]
    if n: print('O',o.name[:55],n,'v %.1f..%.1f'%(mn[0],mx[0]),'z %.2f..%.2f'%(zs[0],zs[1]))
