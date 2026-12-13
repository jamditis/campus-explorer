# ws388 insp388d (read-only, base meshes): the lighter band in the ws387 oblique (renders/wip 20261213-1051, x 310..440, y 152..205)
# projects onto the WEST slope of the CCIS high block near its eave (u ~-5..-2, v ~35..50), not the north eave. List near-flat
# (normal z > 0.90) and all up-facing faces in u -6..1, v 21..58, z 153.5..157.5 with their material, per object.
import bpy
from mathutils import Vector
from collections import defaultdict
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
for ob in bpy.data.objects:
    if ob.type!='MESH' or 'University' in ob.name or ob.hide_render: continue
    me=ob.data
    if len(me.vertices)>300000 or len(me.vertices)==0: continue
    mw=ob.matrix_world; r3=mw.to_3x3()
    bb=[mw@Vector(c) for c in ob.bound_box]
    if max(b.z for b in bb)<153.5 or min(b.z for b in bb)>157.5: continue
    B=[uvz(b) for b in bb]
    if max(b[0] for b in B)<-6 or min(b[0] for b in B)>1 or max(b[1] for b in B)<21 or min(b[1] for b in B)>58: continue
    agg=defaultdict(lambda:[0,0.0,1e9,-1e9,1e9,-1e9,1e9,-1e9,1,0])
    for f in me.polygons:
        n=(r3@f.normal).normalized()
        if n.z<0.3: continue
        c=uvz(mw@f.center)
        if not (-6<c[0]<1 and 21<c[1]<58 and 153.5<c[2]<157.5): continue
        mt=me.materials[f.material_index].name if me.materials and me.materials[f.material_index] else None
        key=(mt,'FLAT' if n.z>0.93 else 'slope')
        a=agg[key]; a[0]+=1; a[1]+=f.area*1.0; a[2]=min(a[2],c[0]); a[3]=max(a[3],c[0]); a[4]=min(a[4],c[1]); a[5]=max(a[5],c[1]); a[6]=min(a[6],c[2]); a[7]=max(a[7],c[2]); a[8]=min(a[8],n.z); a[9]=max(a[9],n.z)
    for k,a in agg.items():
        print('INSP388D %s | %s %s n %d area %.1f u %.2f..%.2f v %.2f..%.2f z %.2f..%.2f nz %.3f..%.3f'%(ob.name[:55],k[0],k[1],a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8],a[9]),flush=True)
