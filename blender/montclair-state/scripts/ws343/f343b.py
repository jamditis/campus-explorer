# ws343 f343b: main ground defects found by the Streets session (#38, 21:29Z Dec 9; PR #390 ground_check).
# (1) WF_east_dorm_LiDAR_terrain_patch_UNVERIFIED: its two east edge columns (x 299, 300) carry single-row height spikes
#     (+1.2 to +36 m over the rows either side, and over the USGS 3DEP 10 m DEM, which falls ~1.5 m from x 296 to x 300) at
#     y 369-373, 409-410, 416-417, 459-460, 500-501. Each spike is replaced by linear interpolation along y between the nearest
#     good rows of the same column.
# (2) WN_south_wood_LiDAR_patch_ext_UNVERIFIED meets WS230_NE_east_gap_fill_3DEP_UNVERIFIED on an L seam (row y 228, x 219-245;
#     column x 245, y 228-262) at different heights (up to 0.76 m fold near (245,234), 1.6 m at (245,262)). Along the seam the
#     gap fill matches the 3DEP DEM to 0.16 m mean, the WN edge is off by 0.60 m mean, so the WN side moves: seam vertices take
#     the gap fill's height and the correction tapers to zero over 5 m into WN (seam x >= 224 only).
import bpy, numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree
TAG='F343B'; OB=bpy.data.objects
o=OB['WF_east_dorm_LiDAR_terrain_patch_UNVERIFIED']; me=o.data; Mw=o.matrix_world; Mi=Mw.inverted()
G={}
for v in me.vertices:
    c=Mw@v.co
    if abs(c.x-round(c.x))<1e-3 and abs(c.y-round(c.y))<1e-3: G.setdefault((round(c.x),round(c.y)),[]).append(v.index)
BAD={x:set() for x in (299,300)}
for ys in ([369,370,371,372,373],[409,410],[416,417],[459,460],[500,501]):
    for x in (299,300): BAD[x].update(ys)
n=0
for x in (299,300):
    for y in sorted(BAD[x]):
        ya=y-1
        while ya in BAD[x]: ya-=1
        yb=y+1
        while yb in BAD[x]: yb+=1
        za=(Mw@me.vertices[G[(x,ya)][0]].co).z; zb=(Mw@me.vertices[G[(x,yb)][0]].co).z
        z=za+(zb-za)*(y-ya)/(yb-ya)
        for i in G[(x,y)]:
            c=Mw@me.vertices[i].co; old=c.z; c.z=z; me.vertices[i].co=Mi@c; n+=1
        print(TAG,'east_dorm',x,y,round(old,2),'->',round(z,2),flush=True)
me.update(); print(TAG,'east_dorm verts fixed',n,flush=True)
A=OB['WS230_NE_east_gap_fill_3DEP_UNVERIFIED']; B=OB['WN_south_wood_LiDAR_patch_ext_UNVERIFIED']
Az={(round((A.matrix_world@v.co).x,1),round((A.matrix_world@v.co).y,1)):(A.matrix_world@v.co).z for v in A.data.vertices}
Bw=[B.matrix_world@v.co for v in B.data.vertices]
# west end (x < 224) left alone: there the gap fill's own edge column climbs 2.2 m in 2 m (x 219-221) and the streets lawn owns
# the ground beside it; moving WN to it made a new 1.1 m step at (218,229) in the ws343b ground check.
seam=[(i,c) for i,c in enumerate(Bw) if (round(c.x,1),round(c.y,1)) in Az and c.x>=224.0]
kd=KDTree(len(seam))
for j,(i,c) in enumerate(seam): kd.insert(Vector((c.x,c.y,0)),j)
kd.balance()
dz={j:Az[(round(c.x,1),round(c.y,1))]-c.z for j,(i,c) in enumerate(seam)}
print(TAG,'seam verts',len(seam),'max |dz|',round(max(abs(v) for v in dz.values()),2),flush=True)
R=5.0; Bi=B.matrix_world.inverted(); moved=0
for i,c in enumerate(Bw):
    (p,j,d)=kd.find(Vector((c.x,c.y,0)))
    if d>R or c.x<221.0: continue
    w=1.0-d/R; c2=c.copy(); c2.z+=dz[j]*w; B.data.vertices[i].co=Bi@c2; moved+=1
B.data.update(); print(TAG,'WN verts moved',moved,flush=True)
