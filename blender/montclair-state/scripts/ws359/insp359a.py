# ws359 insp359a: what fills the F4 tall-group opening (v 16.5-19.0, z 153.4-154.2, u 16.7-17.5): objects, materials, u of vertical faces
import bpy, collections
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
for o in bpy.data.objects:
    if o.type!='MESH': continue
    mw=o.matrix_world; bb=[mw@Vector(c) for c in o.bound_box]
    if max(b.z for b in bb)<153.4 or min(b.z for b in bb)>154.2: continue
    cx=sum(b.x for b in bb)/8; cy=sum(b.y for b in bb)/8
    if abs(cx-15)>150 or abs(cy-200)>150: continue
    d=collections.defaultdict(list)
    for p in o.data.polygons:
        u,v,z=uvz(mw@p.center)
        if 15.8<u<17.5 and 16.5<v<19.0 and 145<z<154.3 and ("lass" in (o.data.materials[p.material_index].name if o.data.materials and o.data.materials[p.material_index] else "")):
            nz=abs((mw.to_3x3()@p.normal).normalized().z)
            mn=o.data.materials[p.material_index].name if o.data.materials and o.data.materials[p.material_index] else '-'
            d[mn].append((round(u,3),round(nz,2)))
    for mn,l in d.items():
        us=sorted(x[0] for x in l); print(o.name[:60],'|',mn,'n',len(l),'u',us[0],us[len(us)//2],us[-1])
