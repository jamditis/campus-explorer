# ws357 insp357b: what is under the new soffit after f357a (u 17.15..18.6, v 8..21, z 153.3..154.2), raw (modifiers off), per object: faces, mats, bbox
import bpy, collections
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
for o in bpy.data.objects:
    if o.type!='MESH' or o.name.startswith('WS356_'): continue
    mw=o.matrix_world; bb=[mw@Vector(c) for c in o.bound_box]
    if max(b.z for b in bb)<153.3 or min(b.z for b in bb)>154.3: continue
    cx=sum(b.x for b in bb)/8; cy=sum(b.y for b in bb)/8
    if abs(cx-15)>150 or abs(cy-200)>150: continue
    pts=[]
    for p in o.data.polygons:
        vs=[uvz(mw@o.data.vertices[i].co) for i in p.vertices]
        c=uvz(mw@p.center)
        if 17.15<c[0]<18.6 and 8<c[1]<21 and 153.3<c[2]<154.2: pts.append((c,p.material_index,abs((mw.to_3x3()@p.normal).normalized().z),[(round(a,2),round(b,2),round(z,2)) for a,b,z in vs]))
    if not pts: continue
    m=collections.Counter(o.data.materials[p[1]].name if o.data.materials and o.data.materials[p[1]] else '-' for p in pts)
    print('B',o.name,len(pts),dict(m),[m_.type for m_ in o.modifiers])
    for p in pts[:12]: print('   c %.2f %.2f %.2f nz %.2f'%(p[0][0],p[0][1],p[0][2],p[2]),p[3][:4])
