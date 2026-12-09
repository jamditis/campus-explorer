# ws343 f343c: (1) the bay-1 stucco infill (z 134.88-142.40, s -1.62..1.62) poked 21 cm down into the top of the service panel
#     (head at 135.09) on its right half and showed as a pale patch inside the louvre frame: the infill is split so it stops at the
#     panel head over s -1.62..-0.4.
# (A first pass also draped a mulch strip from the wall to the bed edge; dropped: the pale sloped band there is the ws330 pebble
#  drip strip WS330_Cole_east_block_wall_pebble_strip_UNVERIFIED, and the mulch strip z-fought with it.)
import bpy, bmesh, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TAG='F343C'; OB=bpy.data.objects
Wn=Vector((0.9733,-0.2303)); W0=Vector((-96.94,-79.7)); tt=Vector((0.2303,0.9733))
def P(s,o,z): q=W0+tt*s+Wn*o; return Vector((q.x,q.y,z))
def wbox(bm,s0,s1,o0,o1,z0,z1,mi=0):
    vs=[bm.verts.new(P(s,o,z)) for z in (z0,z1) for o in (o0,o1) for s in (s0,s1)]
    for f in ((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)):
        fc=bm.faces.new([vs[i] for i in f]); fc.material_index=mi
inf=OB['WS339_Cole_addition_E_bay1_stucco_infill_UNVERIFIED']; Mi=inf.matrix_world.inverted()
bm=bmesh.new(); wbox(bm,-1.62,-0.4,0.0,0.085,135.09,142.40,0); wbox(bm,-0.4,1.62,0.0,0.085,134.88,142.40,0)
for v in bm.verts: v.co=Mi@v.co
bm.to_mesh(inf.data); bm.free(); inf.data.update(); print(TAG,'infill split',flush=True)
