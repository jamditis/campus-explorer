# ws394 insp394b (read-only): identify what the before close-ups show at chosen pixels (rays from the camera, 704x396, 40 mm on 36 mm).
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0)); Z=Vector((0,0,1))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
views={'V1':((3.08,197.90,157.20),(8.30,199.68,154.30),40,[(430,230),(470,200),(560,320),(520,260),(400,175),(350,190),(352,186),(348,200),(240,300),(300,260)]),
       'V2':((18.67,241.81,157.50),(23.63,243.90,154.30),40,[(270,160),(265,165),(350,380),(140,190),(560,75),(330,175)])}
Wd,Hd=704,396
for nm,(c,t,lens,pxs) in views.items():
  c=Vector(c); t=Vector(t); f=(t-c).normalized(); r=f.cross(Z).normalized(); up=r.cross(f)
  for px,py in pxs:
    x=(px/Wd-0.5)*36/lens; y=(0.5-py/Hd)*36/lens*Hd/Wd
    d=(f+r*x+up*y).normalized()
    h,loc,n,i,ob,m=sc.ray_cast(dg,c,d,distance=200)
    if h:
      u,v,z=uvz(loc); mat=''
      try:
        mat=ob.material_slots[ob.data.polygons[i].material_index].material.name if ob.type=='MESH' and len(ob.data.polygons)>i else ''
      except Exception: pass
      print('INSP394B %s px%d,%d: %s | mat %s | u %.2f v %.2f z %.2f | n %.2f %.2f %.2f'%(nm,px,py,ob.name,mat,u,v,z,n.x,n.y,n.z))
    else: print('INSP394B %s px%d,%d: none'%(nm,px,py))
