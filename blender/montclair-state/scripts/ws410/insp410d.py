# ws410 inspect d (no save): classify Speech roof faces by normal and level; list objects over the Speech roof
import bpy, os, math, collections
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
o=bpy.data.objects['Speech Building roof (LiDAR)']; me=o.data; mw=o.matrix_world
A=math.radians(65.4-90); U=Vector((math.cos(A),math.sin(A),0)); V=Vector((-math.sin(A),math.cos(A),0))
cls=collections.Counter()
sl=[]
for p in me.polygons:
    n=(mw.to_3x3()@p.normal).normalized(); c=mw@p.center
    k='up' if n.z>0.95 else ('down' if n.z<-0.95 else ('vert' if abs(n.z)<0.1 else 'slope'))
    cls[(k,p.material_index,round(c.z,1))]+=1
    if k=='slope':
        zs=[round((mw@me.vertices[i].co).z,2) for i in p.vertices]
        sl.append((round(c.dot(U),1),round(c.dot(V),1),round(c.z,2),round(n.z,2),zs,p.material_index,len(p.vertices)))
for k,v in sorted(cls.items()): print('I410D',k,v,flush=True)
print('I410D slope faces',len(sl),flush=True)
for s in sorted(sl): print('I410D slope',s,flush=True)
bb=((-64,))
for ob in bpy.data.objects:
    if ob.type!='MESH' or ob==o: continue
    B=[ob.matrix_world@Vector(cn) for cn in ob.bound_box]
    if max(v.x for v in B)<64 or min(v.x for v in B)>107 or max(v.y for v in B)<109 or min(v.y for v in B)>151: continue
    if max(v.z for v in B)<142.5 or min(v.z for v in B)>150: continue
    print('I410D obj',ob.name,'z %.2f..%.2f nv %d hide_render %s'%(min(v.z for v in B),max(v.z for v in B),len(ob.data.vertices),ob.hide_render),flush=True)
