# ws388 insp388f (read-only, base meshes as in the subset renders): which object/material the close-up camera (wip388.sh V4) sees
# at the plain salmon band (pixels on the band) and at the light corner slab, by BVH rays through those pixels.
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
C=Vector((8.55,246.85,166.0)); T=Vector((17.94,231.24,155.2)); f=35; Wd,H,sens=704,396,36
fwd=(T-C).normalized(); r=fwd.cross(Vector((0,0,1))).normalized(); up=r.cross(fwd)
pix={'band_a':(300,250),'band_b':(200,280),'band_c':(420,200),'corner_slab':(570,165),'tile_ok':(250,180)}
objs=[]
for ob in bpy.data.objects:
    if ob.type!='MESH' or ob.hide_render or len(ob.data.vertices)==0 or len(ob.data.vertices)>400000: continue
    bb=[ob.matrix_world@Vector(c) for c in ob.bound_box]
    if max(b.z for b in bb)<150 or min(b.z for b in bb)>160: continue
    if max(b.x for b in bb)<0 or min(b.x for b in bb)>35 or max(b.y for b in bb)<215 or min(b.y for b in bb)>255: continue
    mw=ob.matrix_world; vs=[mw@v.co for v in ob.data.vertices]
    objs.append((ob,BVHTree.FromPolygons(vs,[tuple(p.vertices) for p in ob.data.polygons])))
print('INSP388F objs',len(objs),flush=True)
for k,(px,py) in pix.items():
    sx=f/sens*Wd; d=(fwd+r*((px-Wd/2)/sx)+up*((H/2-py)/sx)).normalized()
    hits=[]
    for ob,b in objs:
        h=b.ray_cast(C,d)
        if h[0]: hits.append(((h[0]-C).length,ob,h[2],h[0]))
    hits.sort(key=lambda x:x[0])
    for dist,ob,fi,loc in hits[:3]:
        me=ob.data; mt=me.materials[me.polygons[fi].material_index] if me.materials else None
        print('INSP388F %s d %.2f %s f%d mat %s at u %.2f v %.2f z %.2f'%(k,dist,ob.name[:55],fi,mt.name if mt else None,*uvz(loc)),flush=True)
