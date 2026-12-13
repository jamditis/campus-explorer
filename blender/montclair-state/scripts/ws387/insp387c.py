# ws387 insp387c (read-only): WS375 flat soffit faces under the high block north/east eaves (z ~154.18, facing down);
# up-rays with WS375 hidden to find the tile underside above the soffit; wall tops at the wall line.
import bpy, bmesh
from mathutils import Vector
from collections import Counter
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0)); Z=Vector((0,0,1))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
def W(u,v,z): return O+U*u+V*v+Vector((0,0,z))
ob=bpy.data.objects['WS375_CCIS_high_block_eave_trim_hip_cheek_UNVERIFIED']; me=ob.data; mw=ob.matrix_world
print('INSP387C WS375 nv %d nf %d mats %s'%(len(me.vertices),len(me.polygons),[m.name if m else None for m in me.materials]),flush=True)
vc=Counter()
for f in me.polygons:
    n=(mw.to_3x3()@f.normal).normalized()
    if n.z<-0.9:
        P=[uvz(mw@me.vertices[i].co) for i in f.vertices]
        print('INSP387C soffit f%d nverts %d u %.2f..%.2f v %.2f..%.2f z %.3f..%.3f'%(f.index,len(P),min(p[0] for p in P),max(p[0] for p in P),min(p[1] for p in P),max(p[1] for p in P),min(p[2] for p in P),max(p[2] for p in P)),flush=True)
        for i in f.vertices: vc[i]+=1
# faces sharing soffit vertices that are not soffit faces
sv=set(vc)
for f in me.polygons:
    n=(mw.to_3x3()@f.normal).normalized()
    if n.z>=-0.9 and any(i in sv for i in f.vertices):
        P=[uvz(mw@me.vertices[i].co) for i in f.vertices]
        print('INSP387C shares f%d n %.2f %.2f %.2f u %.2f..%.2f v %.2f..%.2f z %.3f..%.3f'%(f.index,n.dot(U),n.dot(V),n.z,min(p[0] for p in P),max(p[0] for p in P),min(p[1] for p in P),max(p[1] for p in P),min(p[2] for p in P),max(p[2] for p in P)),flush=True)
ob.hide_set(True); ob.hide_render=True
for o in bpy.data.objects:
    if o.name.startswith('WS384_CCIS_high_block_eave_brackets'): o.hide_render=True
sc=bpy.context.scene; dg=bpy.context.evaluated_depsgraph_get(); dg.update()
def ray(st,d,maxd=4.0):
    for _ in range(10):
        hit,loc,n,i,o,m=sc.ray_cast(dg,st,d,distance=maxd)
        if not hit: return None
        if o.hide_render or o.name.startswith(('Context_skirt','BD_farfield','WS375_CCIS_high_block_eave_trim','WS384_CCIS')): st=loc+d*0.003; continue
        return loc,o.name
for (u,v) in [(10,56.6),(10,56.8),(10,57.1),(10,57.4),(10,57.6),(16,56.6),(16,57.0),(16,57.4),(17.3,50),(17.5,50),(17.8,50),(18.1,50),(17.3,40),(17.7,40),(18.1,40),(17.5,57.0),(17.9,57.3)]:
    r=ray(W(u,v,154.19),Z)
    print('INSP387C up u %.2f v %.2f -> %s'%(u,v,('%.3f %s'%(r[0].z,r[1][:40]) if r else 'SKY')),flush=True)
for (u,v) in [(10,56.3),(10,56.5),(17.0,50),(17.2,50),(17.0,40)]:
    r=ray(W(u,v,156.5),-Z)
    print('INSP387C down u %.2f v %.2f -> %s'%(u,v,('%.3f %s'%(r[0].z,r[1][:40]) if r else 'NONE')),flush=True)
