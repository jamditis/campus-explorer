# ws395 insp395a (read-only): what sits under / behind the salmon LiDAR roof patch outside the CCIS west wall at W9 (u -0.87..0, v 6.9..9.6).
import bpy, os
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0)); Z=Vector((0,0,1))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
def w(u,v,z): return O+U*u+V*v+Z*z
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
P=print
# 1. objects overlapping the box
for ob in bpy.data.objects:
  if ob.type!='MESH' or not ob.data.vertices: continue
  mw=ob.matrix_world
  cs=[uvz(mw@Vector(c)) for c in ob.bound_box]
  us=[c[0] for c in cs]; vs=[c[1] for c in cs]; zs=[c[2] for c in cs]
  if max(us)<-3 or min(us)>1.5 or max(vs)<5 or min(vs)>11.5 or max(zs)<150 or min(zs)>157: continue
  # count verts in the box
  n=0
  for vt in ob.data.vertices:
    u,v,z=uvz(mw@vt.co)
    if -3<u<1.5 and 5<v<11.5 and 150<z<157: n+=1
  if n: P('INSP395A OBJ %-70s verts_in_box %4d hide_render %s mats %s'%(ob.name[:70],n,ob.hide_render,[s.material.name[:28] if s.material else None for s in ob.material_slots][:4]))
def chain(o,d,maxn=6,dist=10):
  out=[]; s=o.copy()
  for i in range(maxn):
    h=sc.ray_cast(dg,s,d,distance=dist)
    if not h[0]: break
    out.append('%s@%.3f(nz%.2f)'%(h[4].name[:34],uvz(h[1])[2] if d.z!=0 else uvz(h[1])[0],h[2].z))
    s=h[1]+d*0.003
  return out
# 2. down rays
for v in [6.5,6.9,7.2,7.6,8.0,8.4,8.8,9.0,9.2,9.4,9.6,9.9]:
  for u in [-1.6,-1.2,-0.95,-0.8,-0.6,-0.4,-0.2,-0.05,0.1,0.3]:
    P('INSP395A DOWN u%.2f v%.2f: %s'%(u,v,' | '.join(chain(w(u,v,158),-Z))))
# 3. horizontal rays toward +U (from the west) and toward -U (from inside)
for v in [7.0,7.8,8.6,9.3]:
  for z in [152.0,153.0,153.6,153.9,154.1,154.3,154.5]:
    P('INSP395A EAST v%.2f z%.2f: %s'%(v,z,' | '.join(['%s'%x for x in chain(w(-4,v,z),U,maxn=5,dist=8)])))
import sys; sys.stdout.flush(); os._exit(0)
