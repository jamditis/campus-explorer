# ws390 insp390a (read-only): what builds the CCIS high block east eave (u 16.8..19.8, v 18..59, z 151..157); per object counts/bounds;
# WS375 east fascia/soffit faces; tile edge heights; east bay roof near the east wall.
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0)); Z=Vector((0,0,1))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
def W(u,v,z): return O+U*u+V*v+Vector((0,0,z))
for o in bpy.data.objects:
    if o.type!='MESH' or o.name.startswith(('Context_skirt','BD_farfield')): continue
    mw=o.matrix_world; bb=[uvz(mw@Vector(c)) for c in o.bound_box]
    if max(b[0] for b in bb)<16.8 or min(b[0] for b in bb)>19.8 or max(b[1] for b in bb)<18 or min(b[1] for b in bb)>59 or max(b[2] for b in bb)<151 or min(b[2] for b in bb)>157: continue
    P=[uvz(mw@v.co) for v in o.data.vertices]
    S=[p for p in P if 16.8<p[0]<19.8 and 18<p[1]<59 and 151<p[2]<157]
    if not S: continue
    print('INSP390A obj %-70s nv %6d in %5d u %.2f..%.2f v %.2f..%.2f z %.2f..%.2f mats %s'%(o.name[:70],len(P),len(S),min(s[0] for s in S),max(s[0] for s in S),min(s[1] for s in S),max(s[1] for s in S),min(s[2] for s in S),max(s[2] for s in S),[m.name[:30] for m in o.data.materials if m][:4]),flush=True)
sc=bpy.context.scene; dg=bpy.context.evaluated_depsgraph_get()
def ray(st,d,maxd=8.0,skip=()):
    out=[]
    for _ in range(8):
        hit,loc,n,i,o,m=sc.ray_cast(dg,st,d,distance=maxd)
        if not hit: break
        if not o.name.startswith(('Context_skirt','BD_farfield')+skip): out.append('%.3f:%s'%(loc.z if abs(d.z)>0.5 else loc.dot(U)-O.dot(U)+0,o.name[:34]))
        st=loc+d*0.003
    return out
for v in (24,30,36,42,46,50,54,56.5,57.2):
    for u in (16.9,17.4,17.8,18.05,18.2,18.5,18.8,19.2):
        print('INSP390A down u %.2f v %.2f -> %s'%(u,v,' | '.join(ray(W(u,v,158),-Z,maxd=20)[:4])),flush=True)
for v in (24,36,50,56.5):
    print('INSP390A west-ray v %.1f z154.3 -> %s'%(v,' | '.join(ray(W(21,v,154.3),-U,maxd=6)[:5])),flush=True)
