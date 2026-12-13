# ws381 insp381b (read-only): what lies along the high block's west eave near the NW corner (u -6..-2, v 40..57.5):
# faces of every mesh object with centre in that box above z 153.5, summarised per object (u/v/z ranges, materials).
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
for o in bpy.data.objects:
    if o.type!='MESH' or o.hide_render: continue
    mw=o.matrix_world; me=o.data
    # quick bbox reject
    bb=[uvz(mw@Vector(c)) for c in o.bound_box]
    if max(b[0] for b in bb)<-6 or min(b[0] for b in bb)>-2 or max(b[1] for b in bb)<40 or min(b[1] for b in bb)>57.5 or max(b[2] for b in bb)<153.5: continue
    hits=[]
    for f in me.polygons:
        c=uvz(mw@f.center)
        if -6<c[0]<-2 and 40<c[1]<57.5 and c[2]>153.5: hits.append((c,f.material_index,f.normal))
    if not hits: continue
    us=[h[0][0] for h in hits]; vs=[h[0][1] for h in hits]; zs=[h[0][2] for h in hits]
    mats=sorted({(me.materials[h[1]].name if me.materials and me.materials[h[1]] else None) for h in hits},key=str)
    print('I381B %s faces %d u %.2f..%.2f v %.2f..%.2f z %.2f..%.2f mats %s'%(o.name,len(hits),min(us),max(us),min(vs),max(vs),min(zs),max(zs),mats),flush=True)
    if 'coping' in o.name or 'el ' in o.name:
        for h in sorted(hits,key=lambda h:h[0][1])[:80]: print('   c u %.2f v %.2f z %.2f m %d'%(h[0][0],h[0][1],h[0][2],h[1]),flush=True)
