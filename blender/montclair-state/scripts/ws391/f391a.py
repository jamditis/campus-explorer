# ws391 f391a: remove the steep leftover LiDAR eave sheet at the CCIS east bay / high block east wall join (u 16.95..17.7, v 20.2..21.7,
# z 146.2..155.3). Evidence (insp391a/b/c .out): in the "roof (LiDAR)" object, material Eave_tile_top_soffit_under triangles
# (16.95,21.71,146.17)-(16.95,20.21,155.02)-(17.68,20.21,155.29) and (16.95,21.71,146.17)-(17.68,20.21,155.29)-(17.47,21.71,145.95)
# (3.3 and 2.5 m2) plus Eave_fascia_dark_wood slivers on the same edge; at the top the sheet is up to 0.44 m east of the wall face
# (u 17.24), so rays from the ws390 close-up camera hit it as a BACKFACE (dark) at u 17.36-17.57, z 153.96-154.79 before the wall.
# It is a nearly vertical 9 m sheet, not an eave; the real eave here is WS375/WS374. UNVERIFIED: cause = stray LiDAR-derived eave end.
import bpy, bmesh
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
r=next(o for o in bpy.data.objects if o.name.startswith('Center for Computing and Information Science roof (LiDAR)'))
me=r.data; mw=r.matrix_world; r3=mw.to_3x3()
bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
kill=[]
for f in bm.faces:
    mat=r.material_slots[f.material_index].material.name if r.material_slots[f.material_index].material else ''
    if mat not in ('Eave_tile_top_soffit_under','Eave_fascia_dark_wood'): continue
    P=[uvz(mw@v.co) for v in f.verts]
    c=[sum(p[i] for p in P)/len(P) for i in range(3)]
    n=(r3@f.normal).normalized()
    if 16.9<c[0]<17.8 and 20.1<c[1]<21.9 and 145.5<c[2]<155.4 and abs(n.z)<0.5 and max(p[2] for p in P)-min(p[2] for p in P)>0.15:
        kill.append(f); print('F391A del f%d %s A%.3f %s'%(f.index,mat,f.calc_area(),[tuple(round(t,2) for t in p) for p in P]),flush=True)
print('F391A faces deleted',len(kill),flush=True)
bmesh.ops.delete(bm,geom=kill,context='FACES_ONLY')
bm.to_mesh(me); bm.free(); me.update()
