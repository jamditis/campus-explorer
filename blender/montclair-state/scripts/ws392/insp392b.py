# ws392 insp392b (read-only): grid of rays along -U from u 17.35 through the wall plane (u 17.24) at the east bay / high block join, v 20.0..20.7, z 150..156.
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
def W(u,v,z): return O+U*u+V*v+Vector((0,0,z))
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
d=-U
for z in [x*0.25 for x in range(600,625)]:
  row=[]
  for k in range(0,15):
    v=20.0+k*0.05
    h,loc,n,i,ob,m=sc.ray_cast(dg,W(17.35,v,z),d,distance=3)
    if not h: row.append(' --- '); continue
    row.append('%5.2f%s'%(uvz(loc)[0],ob.name[3:5]))
  print('INSP392B z%.2f '%z+' '.join(row),flush=True)
print('INSP392B v: '+' '.join('%5.2f '%(20.0+k*0.05) for k in range(15)))
# wall top / ends
for name in ('WS374_CCIS_high_block_E_wall','WS359_CCIS_E_bay_tall_gr'):
  for o in bpy.data.objects:
    if o.name.startswith(name[:20]) and o.type=='MESH':
      pts=[uvz(o.matrix_world@v.co) for v in o.data.vertices]
      near=[p for p in pts if 16.8<p[0]<17.5 and 19.8<p[1]<21.2]
      if near: print('INSP392B obj',o.name,len(pts),'near n',len(near),'v range',round(min(p[1] for p in near),2),round(max(p[1] for p in near),2),'z',round(min(p[2] for p in near),2),round(max(p[2] for p in near),2))
