# ws392 f392a: close the see-through notch at the wall top of the CCIS east bay / high block east wall join.
# Evidence (insp392a/b .out): rays through the dark speck in the ws391a close-up 2053 pass through the wall plane (u 17.24) for
# v 20.30..20.40, z 154.4..154.9 (and miss everything above z 155); the bay wall (WS359 stucco, raised group) ends at v 20.30 and the
# WS374 high block east wall (WS374_CCIS_high_block_E_N_walls_LIDAR) starts at v 20.45 with its top at z 154.9. Below z 154.25 the
# stucco skin covers it. Change: add a closed stucco box into the WS374 wall object (no new object, so the web chunk plan is unchanged):
# u 17.00..17.235, v 20.27..20.48, z 154.20..154.895 (front face 5 mm behind the neighbours' faces, top 5 mm under the wall top so nothing z-fights).
# UNVERIFIED: no photo of this joint; the infill just closes the geometry gap between two modelled walls.
import bpy, bmesh
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def W(u,v,z): return O+U*u+V*v+Vector((0,0,z))
o=next(o for o in bpy.data.objects if o.name.startswith('WS374_CCIS_high_block_E_N_walls_LIDAR'))
print('F392A mats',[s.material.name if s.material else None for s in o.material_slots],flush=True)
mi=0  # slot 0: confirm from the F392A mats line
mw=o.matrix_world; inv=mw.inverted()
me=o.data; bm=bmesh.new(); bm.from_mesh(me)
u0,u1,v0,v1,z0,z1=17.00,17.235,20.27,20.48,154.20,154.895
c=[[W(u,v,z) for v in (v0,v1)] for u in (u0,u1) for z in (z0,z1)]
vs=[bm.verts.new(inv@W(u,v,z)) for u in (u0,u1) for v in (v0,v1) for z in (z0,z1)]
# index = u*4+v*2+z
def q(a,b,c_,d): 
    f=bm.faces.new((vs[a],vs[b],vs[c_],vs[d])); f.material_index=mi; return f
q(4,6,7,5)   # u1 (front, +U)
q(0,1,3,2)   # u0 (back)
q(2,3,7,6)   # v1
q(0,4,5,1)   # v0
q(1,5,7,3)   # top z1
q(0,2,6,4)   # bottom
bmesh.ops.recalc_face_normals(bm,faces=bm.faces[-6:])
print('F392A added 6 faces; outward check: front normal dot U =',round((mw.to_3x3()@bm.faces[-6].normal).dot(U),2),flush=True)
bm.to_mesh(me); bm.free(); me.update()
