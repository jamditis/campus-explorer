# ws388 f388d: f388c (normals) did not change the plain salmon band (renders/test 20261213-1303). insp388f.out (rays through the
# band pixels of the close-up camera): the band is the LiDAR roof object's own eave strip, material Eave_tile_top_soffit_under (a plain
# salmon colour, no tile texture), lying within 1-2 cm of the QF west eave slab (Roof_tile_or_membrane) along the west eave
# (u -4.8..-3.8, v 33.5..56.6) and the brick block's diagonal eave; the two fight and the plain one wins in most pixels.
# Change (material only, geometry unchanged): the up-facing Eave_tile_top_soffit_under faces of the LiDAR roof west of u -3.4 and the
# QF Roof_tile_or_membrane slab faces there both get WS388_63_CCIS_roof_tile_ring_eave_no_flatmask (f388b's copy of the slope's
# own tile material, normal Z clamped), so the eave strip reads as the same barrel tile as the slope above it. 2018 architect photos:
# the tile runs to the fascia on every CCIS eave.
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
ob=bpy.data.objects['QF_CCIS_windows_red_frames_spandrels_brackets_photo']; me=ob.data; mw=ob.matrix_world
em=bpy.data.materials['WS388_63_CCIS_roof_tile_ring_eave_no_flatmask']
names=[m.name if m else None for m in me.materials]; src=names.index('Roof_tile_or_membrane')
if em.name not in names: me.materials.append(em); names.append(em.name)
k=names.index(em.name); n=0
for f in me.polygons:
    if f.material_index==src:
        P=[uvz(mw@me.vertices[i].co) for i in f.vertices]
        if not all(-12<p[0]<-3.5 and 20<p[1]<57 and 153.8<p[2]<154.6 for p in P): print('F388D skip f%d'%f.index,flush=True); continue
        f.material_index=k; n+=1
me.update(); print('F388D QF Roof_tile_or_membrane faces -> %s: %d'%(em.name,n),flush=True)
r=next(o for o in bpy.data.objects if o.name.startswith('Center for Computing and Information Science roof (LiDAR)')); me=r.data; mw=r.matrix_world; r3=mw.to_3x3()
names=[m.name if m else None for m in me.materials]; src=names.index('Eave_tile_top_soffit_under')
if em.name not in names: me.materials.append(em); names.append(em.name)
k=names.index(em.name); n=0; box=[1e9,-1e9,1e9,-1e9,1e9,-1e9]
for f in me.polygons:
    if f.material_index!=src: continue
    if (r3@f.normal).normalized().z<0.3: continue
    c=uvz(mw@f.center)
    if not (c[0]<-3.4 and 20<c[1]<57.2): continue
    f.material_index=k; n+=1
    for i,x in enumerate(c): box[2*i]=min(box[2*i],x); box[2*i+1]=max(box[2*i+1],x)
me.update(); print('F388D LiDAR roof eave strip tops -> %s: %d (centres u %.2f..%.2f v %.2f..%.2f z %.2f..%.2f)'%(em.name,n,*box),flush=True)
