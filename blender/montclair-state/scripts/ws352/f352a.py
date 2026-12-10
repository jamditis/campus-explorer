# ws352 f352a: CCIS E face (the bay just N of the Schmitt-CCIS link), Joe's photo 09: the ground-floor window sills
# sit level with the top of the tan block base (~0.75 m over grade), like the first window right of the link pier
# (model 139.38-139.41). The model's bay openings came down to 139.11-139.19 (frames/skin) and 138.68 (glass units),
# over a low 0.3 m plinth. Raise the bay's openings to sill 139.38 and carry the tan base band (top 139.30) along the
# S return (v=9.44) and the bay face (u~17.36) to v=23.6. UNVERIFIED: sill height from photo proportion, band extent.
import bpy, bmesh, os
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def P(u,v,z): return O+U*u+V*v+Vector((0,0,z))
def uvof(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V)
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
V0,V1=9.6,23.6; SILL=139.38; TOP=139.30; T=0.04; BOT=137.90
cnt={}
def shift(name,cond,f):
    o=bpy.data.objects[name]; mw=o.matrix_world; mi=mw.inverted(); n=0
    for vt in o.data.vertices:
        w=mw@vt.co; u,v=uvof(w)
        if 16.8<u<17.6 and V0<v<V1 and cond(w.z):
            w2=w.copy(); w2.z=f(w.z); vt.co=mi@w2; n+=1
    o.data.update(); cnt[name]=n
shift('QF_CCIS_stucco_skin_recessed_openings_photo',lambda z:139.1<z<139.3,lambda z:SILL)
shift('QF_CCIS_windows_red_frames_spandrels_brackets_photo',lambda z:139.05<z<139.3,lambda z:z+(SILL-139.11))
shift('QE_CCIS_window_units_entrances_UNVERIFIED',lambda z:138.6<z<139.0,lambda z:z+(SILL-138.68))
print('F352A shifted',cnt)
# outer face of the existing plinth on the bay face (rays at z 138.8)
outs=[]
for v in (9.8,12,15,18,21,23.3):
    ok,loc,n,i,ob,_=sc.ray_cast(dg,P(19.5,v,138.8),-U)
    if ok: outs.append((v,uvof(loc)[0])); print('F352A plinth',v,ob.name[:30],round(uvof(loc)[0],3))
ua=max(u for v,u in outs if v<11)+T; ub=max(u for v,u in outs if v>22)+T
bm=bmesh.new()
def box(c):  # c = 4 (u,v) corners ccw in plan
    vs=[bm.verts.new(P(u,v,BOT)) for u,v in c]+[bm.verts.new(P(u,v,TOP)) for u,v in c]
    for q in [(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]: bm.faces.new([vs[i] for i in q])
# S return: wall face v=9.44, band v 9.40..9.44, u from the WS351 band (14.71) to the bay band's outer face
box([(14.71,9.40),(ua-0.14,9.40),(ua-0.14,9.44),(14.71,9.44)])
# bay face: from v=9.40 to V1, inner face 0.10 m inside the plinth outer face, outer = plinth + T
box([(ua-0.14,9.40),(ua,9.40),(ub,V1),(ub-0.14,V1)])
bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
me=bpy.data.meshes.new('WS352_CCIS_E_bay_tan_block_base_PH09_UNVERIFIED'); bm.to_mesh(me); bm.free()
me.materials.append(bpy.data.materials['QF_CCIS_plinth_tan_ashlar_photo'])
ob=bpy.data.objects.new(me.name,me)
bpy.data.objects['WS351_CCIS_E_face_tan_block_base_PH09_UNVERIFIED'].users_collection[0].objects.link(ob)
print('F352A built',ob.name,'ua',round(ua,3),'ub',round(ub,3),'faces',len(me.polygons))
