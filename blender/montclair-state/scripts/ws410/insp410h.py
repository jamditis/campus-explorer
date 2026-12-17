# ws410 inspect h (no save): vertices of Speech parapet / coping parts in (u,v), and downward faces of the roof
import bpy, os, math, collections, bmesh
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
A=math.radians(65.4-90); U=Vector((math.cos(A),math.sin(A),0)); V=Vector((-math.sin(A),math.cos(A),0))
for nm in ['Roof_parapet','el coping strips Speech Building (generic, UNVERIFIED profile)']:
    o=bpy.data.objects[nm]; mw=o.matrix_world
    print('I410H',nm,'mats',[m.name if m else None for m in o.data.materials],'mods',[m.type for m in o.modifiers],flush=True)
    bm=bmesh.new(); bm.from_mesh(o.data); seen=set()
    for v in bm.verts:
        if v.index in seen: continue
        st=[v]; comp=[]; seen.add(v.index)
        while st:
            a=st.pop(); comp.append(a)
            for e in a.link_edges:
                b=e.other_vert(a)
                if b.index not in seen: seen.add(b.index); st.append(b)
        P=[mw@c.co for c in comp]
        if min(p.z for p in P)<142.5 or max(p.x for p in P)<64 or min(p.x for p in P)>107 or max(p.y for p in P)<109 or min(p.y for p in P)>151: continue
        pts=sorted(set((round(p.dot(U),2),round(p.dot(V),2),round(p.z,2)) for p in P))
        print('I410H  part',len(comp),pts,flush=True)
o=bpy.data.objects['Speech Building roof (LiDAR)']; me=o.data; mw=o.matrix_world
for p in me.polygons:
    n=(mw.to_3x3()@p.normal).normalized()
    if n.z<-0.5:
        print('I410H down face',p.index,[(round((mw@me.vertices[i].co).dot(U),2),round((mw@me.vertices[i].co).dot(V),2),round((mw@me.vertices[i].co).z,2)) for i in p.vertices],p.material_index,flush=True)
