# ws306 f306c (merge208 CHAIN, on ws306b): Segal statue group by the Cole arcade, from Joe's photo 03 (Dec 3 2026,
# refs/joe/03_statues_arcade_plaza_joe_20261203.jpg): SEVEN white life-size figures standing on the brick-banded concrete plaza
# 2-4 m in front of the round-arch arcade, in three clusters of 3, 2 and 2 spread over ~1.5 arches, most turned toward
# camera-left / the arcade, black cafe tables to the right. The model had five walkers spread one by one along ~12 m of the arc.
# Kept on the arc's inner (concave) side where ws88 put them (my choice, UNVERIFIED: which side photo 03 was taken from); its camera then looks roughly west at the
# wall, so camera-left = along the wall toward its south end (+f). Two more figures are copies of walkers A and D (same mesh).
# UNVERIFIED: which way the walker mesh faces (+Y assumed from its forward-reaching bbox), exact spots (+-1 m), heights.
import bpy, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TAG='F306C'; OB=bpy.data.objects
Wl=[o for o in OB if o.name.startswith('Plaza long arched wall ARC_ws88')][0]
P=[Wl.matrix_world@v.co for v in Wl.data.vertices]; B=P  # all verts: the wall is vertical, so its xy footprint is the arc band
# least-squares circle fit (x^2+y^2+Dx+Ey+F=0) through the wall's base vertices
import numpy as np
A=np.array([[p.x,p.y,1.0] for p in B]); bb=np.array([-(p.x*p.x+p.y*p.y) for p in B]); D,E,F=np.linalg.lstsq(A,bb,rcond=None)[0]
C=Vector((-D/2,-E/2)); r=math.sqrt(C.x**2+C.y**2-F)
mv=sum(((Vector((p.x,p.y))-C).normalized() for p in B),Vector((0,0))).normalized(); am=math.atan2(mv.y,mv.x)
ang=[am+math.atan2(mv.x*(p.y-C.y)-mv.y*(p.x-C.x),mv.x*(p.x-C.x)+mv.y*(p.y-C.y)) for p in B]; a0,a1=min(ang),max(ang)  # unwrapped about the wall's mean bearing
# f = 0 at the north end (A0 ~ (-182.8,-73.9)), 1 at the south end
nA=Vector((math.cos(a0),math.sin(a0))); nB=Vector((math.cos(a1),math.sin(a1)))
if (C+nA*r).y<(C+nB*r).y: a0,a1=a1,a0
print(TAG,'arc C',tuple(round(v,2) for v in C),'r',round(r,2),'ends',tuple(round(v,1) for v in C+Vector((math.cos(a0),math.sin(a0)))*r),tuple(round(v,1) for v in C+Vector((math.cos(a1),math.sin(a1)))*r))
dk=OB['COLE_plaza_deck_bs']; dm=dk.matrix_world
T=BVHTree.FromPolygons([dm@v.co for v in dk.data.vertices],[tuple(p.vertices) for p in dk.data.polygons])
def at(f,off):  # off = metres inside the wall face (toward C)
    a=a0+(a1-a0)*f; rad=Vector((math.cos(a),math.sin(a)))
    q=C+rad*(r-0.35-off); tang=Vector((-rad.y,rad.x))*(1 if a1>a0 else -1)  # tangent toward +f (south)
    return q,rad,tang
W=sorted([o for o in OB if o.name.startswith('WS89_Segal_walker_')],key=lambda o:o.name)
assert len(W)==5, [o.name for o in W]
for src in (W[0],W[3]):
    c=src.copy(); c.name=src.name[:18]+('F' if src is W[0] else 'G')+'_copy_ws306_PHOTO_JOE20261203_UNVERIFIED_pose'
    for cl in src.users_collection: cl.objects.link(c)
    if '_OFF' in globals():
        for m in c.modifiers:
            if (src.name,m.name) in _OFF: _OFF.append((c.name,m.name))
    W.append(c)
# (f, inside offset m, heading deg: 0 = camera-left (along the wall, +f), 90 = toward the arcade, -90 = toward the camera)
SP=[(0.600,2.6,10),(0.585,3.1,165),(0.570,2.4,25),      # group of 3 (left in the photo)
    (0.515,2.9,0),(0.505,2.3,-60),                       # group of 2
    (0.455,3.0,-35),(0.445,2.5,20)]                      # group of 2 (right, by the cafe tables)
for o,(f,off,hd) in zip(W,SP):
    q,rad,tang=at(f,off); out=rad  # toward the wall = outward radial from C
    h=math.radians(hd); dv=tang*math.cos(h)+out*math.sin(h)
    hit=T.ray_cast(Vector((q.x,q.y,150)),Vector((0,0,-1)))
    z=hit[0].z if hit[0] else o.location.z
    o.location=(q.x,q.y,z+0.005); o.rotation_euler=(0,0,math.atan2(dv.y,dv.x)-math.pi/2)
    print(TAG,o.name[:34],'f',f,'at',tuple(round(v,2) for v in o.location),'rotz',round(math.degrees(o.rotation_euler.z),1),'deck hit',hit[0] is not None)
bpy.context.view_layer.update()
