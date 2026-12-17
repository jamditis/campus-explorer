# ws406 f406d (CHAIN for run406.sh): Life Hall north pavilion, west eave. Parts of the eave soffit + fascia + rafter tails object
# (fascia top and rafter tail tops) stood up to ~0.3 m above the roof surface along the west eave and read as a dark rod between
# the tile and the barrel course. Vertices of that object in the west eave zone that sit above the roof surface (found by a ray
# down onto the Life Hall roof) are lowered to 3 cm below it. Nothing else moves.
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
U=Vector((0.9777832367586061,-0.20961856290382183,0)); V=Vector((0.20961856290382183,0.9777832367586061,0))
NW=U*-7.92+V*106.88; SW=U*-8.4+V*88.35
t=(SW-NW).normalized(); n=Vector((-t.y,t.x,0))
R=bpy.data.objects['Life Hall roof (LiDAR)']; rm=R.data
T=BVHTree.FromPolygons([R.matrix_world@v.co for v in rm.vertices],[p.vertices[:] for p in rm.polygons])
o=bpy.data.objects['Life Hall eave soffit + fascia + rafter tails']; me=o.data; M=o.matrix_world; Mi=M.inverted(); assert me.users==1
moved=0; mx=0.0
for v in me.vertices:
    w=M@v.co; d=(w-NW).dot(n); vv=w.dot(V)
    if not (-1.4<d<0.3 and 88.6<vv<106.6 and w.z>144.3): continue
    h=T.ray_cast(Vector((w.x,w.y,w.z+3.0)),Vector((0,0,-1)))
    if h[0] is None: continue
    zr=h[0].z
    if w.z>zr-0.02:
        mx=max(mx,w.z-zr); w.z=zr-0.03; v.co=Mi@w; moved+=1
me.update()
o['mx_note_ws406']='ws406: %d verts on the N pavilion west eave lowered under the roof surface (max poke %.2f m)'%(moved,mx)
print('F406D moved',moved,'max poke %.2f'%mx,flush=True)
