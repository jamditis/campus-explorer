import bpy,re,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
F='/workspace/nj-scenes/montclair-state/montclair_state.blend'
with bpy.data.libraries.load(F) as (a,b):
    lamps=[n for n in a.objects if re.search(r'lamp|Lamp|LAMP|lightpost|light_post|globe',n)]
    print('L339 lampnames',len(lamps),lamps[:40])
    b.objects=['Footpaths_OSM','Terrain_LiDAR_DTM_1m','WS330_Cole_north_bed_east_recess_UNVERIFIED','WS11_Cole_SW_bed_walk_bridge_UNVERIFIED']
for o in b.objects: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update()
def bvh(o):
    me=o.data; M=o.matrix_world
    return BVHTree.FromPolygons([M@v.co for v in me.vertices],[tuple(p.vertices) for p in me.polygons])
T={o.name:o for o in b.objects}
fp=T['Footpaths_OSM']; me=fp.data; M=fp.matrix_world
n=0
for p in me.polygons:
    c=M@p.center
    if -102<c.x<-78 and -78<c.y<-58 and p.normal.z>0.5:
        vs=[M@me.vertices[i].co for i in p.vertices]
        print('P339 fp',tuple(round(x,1) for x in c),len(vs),'x %.1f..%.1f y %.1f..%.1f'%(min(v.x for v in vs),max(v.x for v in vs),min(v.y for v in vs),max(v.y for v in vs))); n+=1
        if n>60: break
bt=bvh(T['Terrain_LiDAR_DTM_1m']); bb=bvh(T['WS330_Cole_north_bed_east_recess_UNVERIFIED'])
def gz(x,y):
    out=[]
    for t in (bt,bb):
        h=t.ray_cast(Vector((x,y,200)),Vector((0,0,-1)))
        out.append(round(h[0].z,2) if h[0] else None)
    return out
for x,y in [(-95,-86),(-92,-84),(-90,-80),(-90,-76),(-90,-73),(-94,-73),(-90,-70),(-90,-66),(-95,-70),(-97,-82),(-96,-78),(-95.5,-74),(-94.8,-71),(-94,-68),(-93.5,-65)]:
    print('G339',x,y,gz(x,y))
