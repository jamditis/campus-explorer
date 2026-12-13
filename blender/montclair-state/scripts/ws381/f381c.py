# ws381 f381c: leftover metal coping strip lying on the west tile slope of the high block (NW corner check renders/test 2040:
# a thin white line on the tiles ~0.6-0.8 m outside the wall line, inboard of the red eave fascia at u ~-4.8; insp381b.out:
# 'el coping strips ...' faces u -4.31..-3.90, v 44.5..54.85, top ~154.38, tile around them at ~154.3). It is a Dec 5 grey-roof
# edge piece; the slope there has been tile since ws366/ws379. Delete strip faces with all verts in u -4.45..-3.75, v 22.6..56.2,
# z > 153.9 (high block west slope, north of the brick block; the brick block coping south of v 22.5 is kept), and the WS380 stub
# that carried that strip to the north cap (WS380 faces with all verts in u -4.15..-3.77, v 54.8..56.13).
import bpy, bmesh
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
def run(name,ok):
    o=bpy.data.objects[name]; mw=o.matrix_world; bm=bmesh.new(); bm.from_mesh(o.data)
    dl=[f for f in bm.faces if all(ok(*uvz(mw@v.co)) for v in f.verts)]
    for f in dl:
        c=uvz(mw@f.calc_center_median()); print('F381C del %s u %.2f v %.2f z %.2f'%(name[:24],*c),flush=True)
    bmesh.ops.delete(bm,geom=dl,context='FACES')
    lone=[v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm,geom=lone,context='VERTS')
    bm.to_mesh(o.data); bm.free(); o.data.update(); print('F381C',name,'deleted',len(dl),'faces left',len(o.data.polygons),flush=True)
cop=[o.name for o in bpy.data.objects if o.type=='MESH' and 'el coping strips' in o.name and 'Comput' in o.name]
for n in cop: run(n,lambda u,v,z: -4.45<u<-3.75 and 22.6<v<56.2 and z>153.9)
run('WS380_CCIS_N_eave_coping_cap_W_of_step_UNVERIFIED',lambda u,v,z: -4.15<u<-3.77 and 54.8<v<56.13)
