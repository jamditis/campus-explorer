# ws356 insp356a: what sits above the CCIS E bay (u 10..22, v 5..30, z>153.5): objects, materials, z/u ranges (roof/eave check)
import bpy, collections
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvof(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V)
for o in bpy.data.objects:
    if o.type!='MESH': continue
    mw=o.matrix_world; me=o.data; pts=[]
    bb=[mw@Vector(c) for c in o.bound_box]
    if max(b.z for b in bb)<153.5: continue
    cx=sum(b.x for b in bb)/8; 
    if abs(cx-15)>120: continue
    for p in me.polygons:
        w=mw@p.center
        if w.z<153.5 or w.z>170: continue
        u,v=uvof(w)
        if 10<u<22 and 5<v<30: pts.append((u,v,w.z,p.material_index,abs((mw.to_3x3()@p.normal).normalized().z),p.area))
    if not pts: continue
    mats=collections.Counter(me.materials[p[3]].name if me.materials and p[3]<len(me.materials) and me.materials[p[3]] else '-' for p in pts)
    print('O',o.name,'faces',len(pts),'mats',dict(mats),'mods',[m.type for m in o.modifiers])
    print('   u %.2f..%.2f v %.2f..%.2f z %.2f..%.2f'%(min(p[0] for p in pts),max(p[0] for p in pts),min(p[1] for p in pts),max(p[1] for p in pts),min(p[2] for p in pts),max(p[2] for p in pts)))
    # profile along u at v 15..17
    prof=collections.defaultdict(list)
    for p in pts:
        if 14<p[1]<18: prof[round(p[0]*2)/2].append((round(p[2],2),round(p[4],2)))
    for k in sorted(prof): print('    u',k, sorted(set(prof[k]))[:8])
