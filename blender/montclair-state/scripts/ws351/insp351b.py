import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uv(p): d=Vector((p[0],p[1],0))-O; return d.dot(U),d.dot(V)
for o in bpy.data.objects:
    if o.type!='MESH' or o.hide_render: continue
    mw=o.matrix_world
    bb=[mw@Vector(c) for c in o.bound_box]
    if max(b.x for b in bb)<0 or min(b.x for b in bb)>60 or max(b.y for b in bb)<170 or min(b.y for b in bb)>240: continue
    for p in o.data.polygons:
        n=(mw.to_3x3()@p.normal).normalized()
        if abs(n.z)>0.3 or p.area<0.5: continue
        vs=[mw@o.data.vertices[i].co for i in p.vertices]; zs=[v.z for v in vs]
        if min(zs)>139.6: continue
        us=[uv(v) for v in vs]
        mat=o.data.materials[p.material_index].name if o.data.materials and o.data.materials[p.material_index] else None
        print('F',o.name[:60],'n(%.2f,%.2f)'%(n.dot(U),n.dot(V)),'u[%.1f,%.1f] v[%.1f,%.1f] z[%.2f,%.2f]'%(min(a for a,b in us),max(a for a,b in us),min(b for a,b in us),max(b for a,b in us),min(zs),max(zs)),mat)
