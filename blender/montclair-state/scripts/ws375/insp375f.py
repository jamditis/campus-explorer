import bpy
from mathutils import Vector
FILE='/workspace/nj-scenes/montclair-state/montclair_state_ws375a.blend'
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
with bpy.data.libraries.load(FILE) as (a,b):
    b.objects=[n for n in a.objects if ('CCIS' in n or 'Computing' in n) and not n.startswith('QE_ref')]
for o in b.objects:
    if o.type!='MESH': continue
    mw=o.matrix_world; me=o.data
    for p in me.polygons:
        vs=[uvz(mw@me.vertices[i].co) for i in p.vertices]
        us=[x[0] for x in vs]; vv=[x[1] for x in vs]; zs=[x[2] for x in vs]
        n=(mw.to_3x3()@p.normal).normalized()
        if 16.3<min(us) and max(us)<17.6 and max(vv)>17.5 and min(vv)<24.5 and max(zs)>146 and min(zs)<149 and p.area>0.5:
            print('F %s f%d u%.2f..%.2f v%.2f..%.2f z%.1f..%.1f n(u%.2f v%.2f) A%.1f %s'%(o.name[:40],p.index,min(us),max(us),min(vv),max(vv),min(zs),max(zs),n.dot(U),n.dot(V),p.area,me.materials[p.material_index].name[:20]))
