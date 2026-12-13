# ws387 insp387a (read-only): (1) bracket material faces in the QF CCIS object by region and the material colours;
# (2) rays from the ws384/ws386 NE close-up camera at the NE corner of the high block north eave (the dark slot under the hip cap).
import bpy
from mathutils import Vector
from collections import defaultdict
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
def W(u,v,z): return O+U*u+V*v+Vector((0,0,z))
def col(m):
    if not m: return None
    if m.use_nodes:
        for n in m.node_tree.nodes:
            if n.type=='BSDF_PRINCIPLED': return tuple(round(x,3) for x in n.inputs['Base Color'].default_value[:3])
    return tuple(round(x,3) for x in m.diffuse_color[:3])
for mn in ('QF_CCIS_bracket_darkred_photo','WS375_CCIS_high_block_eave_darkred'):
    m=bpy.data.materials.get(mn); print('INSP387A MAT',mn,col(m),'users',m.users if m else None,flush=True)
users=defaultdict(int)
for ob in bpy.data.objects:
    if ob.type!='MESH': continue
    for s in ob.material_slots:
        if s.material and s.material.name=='QF_CCIS_bracket_darkred_photo': users[ob.name]+=1
print('INSP387A bracket mat objects',dict(users),flush=True)
ob=bpy.data.objects['QF_CCIS_windows_red_frames_spandrels_brackets_photo']; me=ob.data; mw=ob.matrix_world
print('INSP387A QF slots',[s.material.name if s.material else None for s in ob.material_slots],flush=True)
bi=[i for i,s in enumerate(ob.material_slots) if s.material and s.material.name=='QF_CCIS_bracket_darkred_photo']
cl=defaultdict(list)
for f in me.polygons:
    if f.material_index in bi:
        u,v,z=uvz(mw@f.center); cl[(round(u),round(v))].append((u,v,z,f.index))
for k in sorted(cl):
    L=cl[k]; print('INSP387A BR u~%d v~%d n=%d z %.2f..%.2f'%(k[0],k[1],len(L),min(x[2] for x in L),max(x[2] for x in L)),flush=True)
sc=bpy.context.scene; dg=bpy.context.evaluated_depsgraph_get()
cam=Vector((55.90,241.05,150.5))
for du in (-0.6,-0.3,0.0,0.3):
    for dv in (-0.6,-0.3,0.0,0.3,0.6):
        for z in (153.9,154.1,154.3,154.5):
            t=W(18.3+du,57.65+dv,z); d=(t-cam).normalized()
            hit,loc,n,i,o,m=sc.ray_cast(dg,cam,d,distance=80)
            if not hit: print('INSP387A RAY du %.1f dv %.1f z %.1f SKY'%(du,dv,z)); continue
            mm=o.data.materials[o.data.polygons[i].material_index].name if o.type=='MESH' and o.data.materials else '?'
            hu,hv,hz=uvz(loc); back=n.dot(d)>0
            print('INSP387A RAY du %.1f dv %.1f z %.1f -> u %.2f v %.2f z %.2f %s %s face %d back %s'%(du,dv,z,hu,hv,hz,o.name[:34],mm[:30],i,back),flush=True)
