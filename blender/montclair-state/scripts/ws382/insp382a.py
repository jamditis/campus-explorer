# ws382 insp382a (read-only): north eave band of the CCIS high block (u -6..20, v 54..58, z>153.5): per object, faces, ranges, materials;
# plus material details (base colour) for the eave fascia / cap materials.
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
mats=set()
for o in bpy.data.objects:
    if o.type!='MESH' or o.hide_render: continue
    if 'University' in o.name: continue
    mw=o.matrix_world; me=o.data
    bb=[uvz(mw@Vector(c)) for c in o.bound_box]
    if max(b[0] for b in bb)<-6 or min(b[0] for b in bb)>20 or max(b[1] for b in bb)<54 or min(b[1] for b in bb)>58 or max(b[2] for b in bb)<153.5: continue
    per={}
    for f in me.polygons:
        c=uvz(mw@f.center)
        if -6<c[0]<20 and 54<c[1]<58 and c[2]>153.5:
            m=me.materials[f.material_index].name if me.materials and me.materials[f.material_index] else None
            per.setdefault(m,[]).append(c)
    for m,hs in per.items():
        mats.add(m)
        us=[h[0] for h in hs]; vs=[h[1] for h in hs]; zs=[h[2] for h in hs]
        print('I382A %s | %s | faces %d u %.2f..%.2f v %.2f..%.2f z %.2f..%.2f'%(o.name,m,len(hs),min(us),max(us),min(vs),max(vs),min(zs),max(zs)),flush=True)
for m in sorted(mats,key=str):
    if m is None: continue
    mt=bpy.data.materials[m]; bc=None
    if mt.use_nodes:
        for n in mt.node_tree.nodes:
            if n.type=='BSDF_PRINCIPLED': bc=tuple(round(x,3) for x in n.inputs['Base Color'].default_value)
    print('MAT382A',m,bc,tuple(round(x,3) for x in mt.diffuse_color),flush=True)
