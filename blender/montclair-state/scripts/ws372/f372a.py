# ws372 f372a: CCIS brick block south-end coping notch (W-lawn eye view, ws367 item; probe371b + probe372a).
# The notch is the south section's west eave end at v 6.9..8.3 (u -0.87..0.03): its end soffit (Eave_tile_top_soffit_under) and end
# fascia (Eave_fascia_dark_wood) are LiDAR drapes that run from the eave (z 154.3..154.67) straight down to z ~147, so from the W/SW a
# salmon wedge and a dark strip hang under the junction with the brick block's coping (probe372a: evaluated faces 25362/25363 at z 153.8,
# 28121). Fix: in 'Center for Computing and Information Science roof (LiDAR)' raise the low vertices (z < 153.9) of those drape faces to
# the fascia bottom (153.98) so the eave end stops at the eave like the rest of the fascia. Only vertices used solely by soffit/fascia
# faces are moved; a vertex shared with the stucco walls is split off for the drape faces (bmesh face_vert_separate) and the copy moved. Real eave-end detail UNVERIFIED (no photo of this corner).
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uv(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V)
ro=bpy.data.objects['Center for Computing and Information Science roof (LiDAR)']
me=ro.data; mw=ro.matrix_world; inv=mw.inverted()
mn=[m.name if m else '' for m in me.materials]
EAVE={'Eave_tile_top_soffit_under','Eave_fascia_dark_wood'}
drape=[]
for p in me.polygons:
    vs=[mw@me.vertices[i].co for i in p.vertices]
    c=sum(vs,Vector())/len(vs); cu,cv=uv(c)
    if mn[p.material_index] in EAVE and -1.0<cu<0.1 and 6.8<cv<8.35 and min(v.z for v in vs)<150.0 and max(v.z for v in vs)>153.9:
        drape.append(p.index)
users={}
for p in me.polygons:
    for i in p.vertices: users.setdefault(i,[]).append(p.index)
moved=0; skipped=[]
for fi in drape:
    for i in me.polygons[fi].vertices:
        w=mw@me.vertices[i].co
        if w.z<153.9:
            if all(mn[me.polygons[q].material_index] in EAVE for q in users[i]):
                if w.z!=153.98:
                    w.z=153.98; me.vertices[i].co=inv@w; moved+=1
            else: skipped.append((i,[mn[me.polygons[q].material_index] for q in users[i]]))
# shared low vertices: separate them from the drape faces only, then raise the separated copies
import bmesh
bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
split=0
for fi in drape:
    f=bm.faces[fi]
    for v in list(f.verts):
        w=mw@v.co
        if w.z<153.9 and any(mn[g.material_index] not in EAVE for g in v.link_faces):
            nv=bmesh.utils.face_vert_separate(f,v)
            w.z=153.98; nv.co=inv@w; split+=1
bm.to_mesh(me); bm.free()
me.update()
print('F372A split',split,flush=True)
print('F372A drape faces',drape,'verts moved',moved,'skipped',skipped[:6],flush=True)
assert drape and moved>0
