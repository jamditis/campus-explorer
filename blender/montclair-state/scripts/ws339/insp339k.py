import bpy,math,re
from mathutils import Vector
from mathutils.bvhtree import BVHTree
F='/workspace/nj-scenes/montclair-state/montclair_state_ws339b.blend'
with bpy.data.libraries.load(F) as (a,b):
    b.objects=['Footpaths_OSM','RZ2_SC_LiDAR_ground_patch_UNVERIFIED','M3a_north_LiDAR_DTM_1m_ext_y515_UNVERIFIED_seam','QG_north_strip_LiDAR_terrain_patch','Terrain_LiDAR_DTM_1m']
for o in b.objects: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update()
bv={}
for o in b.objects:
    M=o.matrix_world; bv[o.name]=BVHTree.FromPolygons([M@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])
for x in (-9.5,-7.7,-6.0):
  for y in (333.7,334.5,335.5,337,339,341,343,346):
    r={}
    for n,t in bv.items():
        h=t.ray_cast(Vector((x,y,300)),Vector((0,0,-1)))
        if h[0]: r[n[:8]]=round(h[0].z,2)
    print('R339',x,y,r)
fp=b.objects[0]; me=fp.data; M=fp.matrix_world
for p in me.polygons:
    c=M@p.center
    if abs(c.x+8)<10 and 330<c.y<350 and p.normal.z>0.5:
        vs=[M@me.vertices[i].co for i in p.vertices]; print('P339',[tuple(round(q,1) for q in v) for v in vs])
