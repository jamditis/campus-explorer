# ws395 insp395d (read-only): the black area south of the CCIS high block tile roof in test 20261214-0442: first hits of down rays
# over u 0..9, v 3..12 (object, z, normal z).
import bpy, os
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0)); Z=Vector((0,0,1))
def w(u,v,z): return O+U*u+V*v+Z*z
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
for v in [12,11,10,9.5,9,8.5,8,7.5,7,6.5,6,5,4,3]:
  row=[]
  for u in [0.3,1,2,3,4,5,6,7,8,9]:
    h=sc.ray_cast(dg,w(u,v,170),-Z,distance=40)
    row.append('%s%.2f'%(h[4].name[:6].replace(' ','_'),h[1].z) if h[0] else '-')
  print('INSP395D v%5.1f '%v+' '.join('%14s'%r for r in row))
import sys; sys.stdout.flush(); os._exit(0)
