# ws371 f371b: CCIS brick block NW coping end (W lawn eye view, ws367 notch). The ws367 flat-roof membrane ends in a triangle
# (-7.82,22.01) (-7.72,22.50) (-8.56,22.50) at 154.62 that runs past the brick block's NW corner over the stucco bay's tile eave
# (153.92 on the facade line), and nothing closes the 0.7 m between the eave and that sheet along the facade line. From the SW you see
# the closure behind it in shadow and, through it, into the building (probe371a: rays reach u 7.5, v 41). The coping's end cap stops
# at 154.45, so the gap behind the tan brick strip under the coping is open at its end as well.
# Fix: a stucco wall on the facade line from (-7.82,22.01) to (-8.56,22.50), from just under the eave top to the membrane edge
# (the stucco wall below carried up to the roof it meets), and a short tan brick return closing the brick strip's end back to the
# facade line. New object, own stucco material copy (see f371a) so the web export keeps it in its own wall mesh.
# UNVERIFIED: no photo of this corner; the face follows the existing roof edges.
import bpy, bmesh
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def W(u,v,z): return O+U*u+V*v+Vector((0,0,z))
ro=bpy.data.objects['Center for Computing and Information Science roof (LiDAR)']
st=[m for m in ro.data.materials if m and m.name=='Wall_stucco_mission'][0]
br=[m for m in bpy.data.materials if m.name.startswith('WS325_CCIS_W_facade_tan_brick')][0]
nm='WS371_CCIS_brick_block_NW_end_wall_UNVERIFIED'
sm=st.copy(); sm.name='WS371_CCIS_NW_end_wall_stucco'; sm['own_mesh']=nm
bm=bmesh.new()
def quad(pts,mi):
    f=bm.faces.new([bm.verts.new(tuple(W(*p))) for p in pts]); f.material_index=mi; return f
A=(-7.82,22.01); B=(-8.56,22.50)
# facade-line wall, 0.10 thick inward (+v side) so it reads from both sides; bottom 153.89 (under the eave top 153.92 on this line)
z0,z1=153.89,154.60
nu,nv=0.5508,0.8346  # inward normal of the facade line (-0.8346,0.5508)
Ai=(A[0]+nu*0.10,A[1]+nv*0.10); Bi=(B[0]+nu*0.10,min(B[1]+nv*0.10,22.495))
quad([(A[0],A[1],z0),(B[0],B[1],z0),(B[0],B[1],z1),(A[0],A[1],z1)],0)          # outer face (faces SW)
quad([(Bi[0],Bi[1],z0),(Ai[0],Ai[1],z0),(Ai[0],Ai[1],z1),(Bi[0],Bi[1],z1)],0)  # inner face
quad([(B[0],B[1],z0),(Bi[0],Bi[1],z0),(Bi[0],Bi[1],z1),(B[0],B[1],z1)],0)      # west end
quad([(A[0],A[1],z1),(B[0],B[1],z1),(Bi[0],Bi[1],z1),(Ai[0],Ai[1],z1)],0)      # top (under the membrane edge)
# brick return at the end of the tan strip under the coping: outer strip end (-8.01,21.99) back to the facade line (-7.943,22.091)
quad([(-8.01,21.99,153.87),(-7.943,22.091,153.87),(-7.943,22.091,154.45),(-8.01,21.99,154.45)],1)
bm.normal_update()
me=bpy.data.meshes.new(nm); bm.to_mesh(me); bm.free()
me.materials.append(sm); me.materials.append(br)
ob=bpy.data.objects.new(nm,me); ro.users_collection[0].objects.link(ob)
print('F371B',nm,'faces',len(me.polygons),'materials',[m.name for m in me.materials],'collection',ro.users_collection[0].name,flush=True)
