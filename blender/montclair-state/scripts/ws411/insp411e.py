# probe eye cameras: ground z under each camera spot, and what the view ray towards the target hits first
import bpy,os,math
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
A=math.radians(65.4-90); U=Vector((math.cos(A),math.sin(A),0)); V=Vector((-math.sin(A),math.cos(A),0))
def W(u,v): p=U*u+V*v; return p.x,p.y
for nm,(cu,cv,tu,tv) in {'E2':(55,140,36,150),'E3':(52,158,36,152),'W2':(-20,152,18,155),'SW':(5,130,20,148),'SE':(55,128,36,145),'E4':(60,150,36,150)}.items():
    x,y=W(cu,cv); tx,ty=W(tu,tv)
    hits=[]; o=Vector((x,y,300)); d=Vector((0,0,-1))
    for k in range(5):
        ok,loc,nor,idx,ob,mat=sc.ray_cast(dg,o,d,distance=400)
        if not ok: break
        hits.append((ob.name[:30],round(loc.z,2),ob.hide_render))
        if not ob.hide_render: break
        o=loc+d*0.01
    gz=hits[-1][1] if hits else None
    cam=Vector((x,y,(gz or 140)+1.6)); tgt=Vector((tx,ty,(gz or 140)+5))
    dd=(tgt-cam).normalized(); ok,loc,nor,idx,ob,mat=sc.ray_cast(dg,cam+dd*0.05,dd,distance=200)
    print('I411E',nm,'cam %.1f,%.1f,%.2f tgt %.1f,%.1f,%.1f'%(x,y,cam.z,tx,ty,tgt.z),'down',hits,'view first hit',(ob.name[:40],round((loc-cam).length,1)) if ok else None,flush=True)
