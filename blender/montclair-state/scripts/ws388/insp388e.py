# ws388 insp388e (read-only): the plain salmon band on the west slope (test 20261213-1259) = QF_CCIS_windows_red_frames_spandrels_brackets_photo
# face with Roof_tile_or_membrane (22.9 m2, insp388d)? Object transform, the big face's vertices, and every Roof_tile_or_membrane face of QF.
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
ob=bpy.data.objects['QF_CCIS_windows_red_frames_spandrels_brackets_photo']; me=ob.data; mw=ob.matrix_world; r3=mw.to_3x3()
print('INSP388E QF loc',tuple(ob.location),'rot',tuple(ob.rotation_euler),'scale',tuple(ob.scale),'parent',ob.parent,'nv',len(me.vertices),'nf',len(me.polygons),'uv',[l.name for l in me.uv_layers],'mods',[m.type for m in ob.modifiers],flush=True)
print('INSP388E mats',[m.name if m else None for m in me.materials],flush=True)
for f in me.polygons:
    mt=me.materials[f.material_index]
    if not mt or mt.name!='Roof_tile_or_membrane': continue
    n=(r3@f.normal).normalized(); P=[uvz(mw@me.vertices[i].co) for i in f.vertices]
    print('INSP388E QF roof f%d nv %d area %.2f n(u,v,z) %.3f %.3f %.3f verts %s'%(f.index,len(P),f.area,n.dot(U),n.dot(V),n.z,' '.join('(%d %.2f %.2f %.3f)'%(i,*p) for i,p in zip(f.vertices,P))),flush=True)
# the WS363 tile slope height just inside the wall along the west eave (base mesh BVH of the LiDAR roof)
from mathutils.bvhtree import BVHTree
r=next(o for o in bpy.data.objects if o.name.startswith('Center for Computing and Information Science roof (LiDAR)'))
rv=[r.matrix_world@v.co for v in r.data.vertices]; bvh=BVHTree.FromPolygons(rv,[tuple(p.vertices) for p in r.data.polygons])
for v in (34,38,42,46,50,54):
    row=[]
    for u in (-5.6,-5.2,-4.8,-4.4,-4.0,-3.5,-3.0,-2.0,-1.0):
        p=O+U*u+V*v; h=bvh.ray_cast(Vector((p.x,p.y,170)),Vector((0,0,-1)))
        row.append('%.1f:%s'%(u,'%.2f'%h[0].z if h[0] else '-'))
    print('INSP388E LiDAR roof top v=%d '%v+' '.join(row),flush=True)
