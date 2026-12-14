# ws396 insp396a (read-only): south end of the CCIS high block. Horizontal rays from the south (v -10 -> +v) at several heights/us,
# and down rays at fine v steps; object, material, hit position.
import bpy, os, sys
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0)); Z=Vector((0,0,1))
def w(u,v,z): return O+U*u+V*v+Z*z
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
print('== horizontal rays from the south (first hit): u, z -> v, obj, mat')
for z in [147,148,149,150,151,152,153,153.5,154,154.5]:
  row=[]
  for u in [0.5,2,4,6,8,10,12,14]:
    h=sc.ray_cast(dg,w(u,-10,z),V,distance=40)
    if h[0]:
      p=uvz(h[1]); m=h[4].material_slots[h[3] and 0].material.name if False else ''
      try: m=h[4].material_slots[h[4].data.polygons[h[3]].material_index].material.name[:14]
      except Exception: m='?'
      row.append('%5.2f:%s:%s'%(p[1],h[4].name[:12].replace(' ','_'),m))
    else: row.append('-')
  print('INSP396A z%6.1f '%z+' | '.join(row))
print('== down rays u 0.5..14 at v 6..10.5 (z, obj, mat)')
for v in [10.5,10,9.5,9.25,9,8.75,8.5,8.25,8,7.75,7.5,7,6.5,6]:
  row=[]
  for u in [0.5,2,4,6,8,10,12,14]:
    h=sc.ray_cast(dg,w(u,v,170),-Z,distance=40)
    if h[0]:
      try: m=h[4].material_slots[h[4].data.polygons[h[3]].material_index].material.name[:10]
      except Exception: m='?'
      row.append('%6.2f:%s:%s'%(h[1].z,h[4].name[:10].replace(' ','_'),m))
    else: row.append('-')
  print('INSP396A v%5.2f '%v+' | '.join(row))
sys.stdout.flush(); os._exit(0)
