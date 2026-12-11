# ws356 insp356b: same as insp356a but EVALUATED (modifiers re-enabled on CCIS/QF/QE objects only): eave profile over the E bay
import bpy, collections
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvof(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V)
sel=[o for o in bpy.data.objects if o.type=='MESH' and ('CCIS' in o.name or 'Computing' in o.name)]
for o in sel:
    for m in o.modifiers: m.show_viewport=True
dg=bpy.context.evaluated_depsgraph_get()
for o in sel:
    oe=o.evaluated_get(dg); me=oe.to_mesh(); mw=o.matrix_world; pts=[]
    for p in me.polygons:
        w=mw@p.center
        if w.z<152.5 or w.z>170: continue
        u,v=uvof(w)
        if 15<u<22 and 5<v<30: pts.append((u,v,w.z,p.material_index,round((mw.to_3x3()@p.normal).normalized().z,2),p.area))
    if pts:
        mats=collections.Counter(me.materials[p[3]].name if me.materials and p[3]<len(me.materials) and me.materials[p[3]] else '-' for p in pts)
        print('O',o.name,'faces',len(pts),dict(mats))
        prof=collections.defaultdict(set)
        for p in pts:
            if 15.5<p[1]<17.5: prof[round(p[0]*4)/4].add((round(p[2],2),p[4],(me.materials[p[3]].name[:10] if me.materials and me.materials[p[3]] else '-')))
        for k in sorted(prof): print('    u',k, sorted(prof[k])[:10])
    oe.to_mesh_clear()
