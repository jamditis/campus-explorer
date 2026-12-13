# ws381 insp381a (read-only): hip edges on the CCIS high block roof objects (tile faces whose normals differ in plan by > 40 deg,
# edge sloped), in the CCIS (u,v) frame. Also lists the existing ridge/hip cap objects.
import bpy, bmesh, math
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
names=[o.name for o in bpy.data.objects if o.type=='MESH' and (o.name.startswith('WS3') and 'CCIS' in o.name)]
print('I381 objs',names,flush=True)
for n in names:
    o=bpy.data.objects[n]; mw=o.matrix_world
    mats=[m.name if m else None for m in o.data.materials]
    bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(mw); bm.normal_update()
    out=[]
    for e in bm.edges:
        if len(e.link_faces)!=2: continue
        f1,f2=e.link_faces
        n1,n2=f1.normal,f2.normal
        if n1.z<0.3 or n2.z<0.3 or n1.z>0.97 or n2.z>0.97: continue
        a=Vector((n1.x,n1.y)).normalized(); b=Vector((n2.x,n2.y)).normalized()
        ang=math.degrees(math.acos(max(-1,min(1,a.dot(b)))))
        if ang<40: continue
        p,q=e.verts[0].co,e.verts[1].co
        if abs(p.z-q.z)<0.05: continue
        A=uvz(p);B=uvz(q)
        out.append((round(A[0],2),round(A[1],2),round(A[2],2),round(B[0],2),round(B[1],2),round(B[2],2),round(ang),mats[f1.material_index] if mats else None))
    bm.free()
    print('I381',n,'mats',mats,'hip edges',len(out),flush=True)
    for r in sorted(out)[:60]: print('  ',r,flush=True)
