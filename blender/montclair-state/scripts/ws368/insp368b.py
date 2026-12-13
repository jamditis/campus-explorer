# ws368 insp368b (read-only): heights of the hip tile mesh, LiDAR roof and decks at test points around the deck north end
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def W(u,v): return O+U*u+V*v
B={}
for n in ['WS368_CCIS_N_end_hip_tile_ORTHO_UNVERIFIED','Center for Computing and Information Science roof (LiDAR)','WS368_CCIS_deck_north_end_ORTHO_UNVERIFIED','WS365_CCIS_flat_roof_deck_ORTHO_UNVERIFIED']:
    o=bpy.data.objects[n]; bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); B[n[:5]+n[-12:-11]+n[5:12]]=BVHTree.FromBMesh(bm); bm.free()
for u,v in [(0.1,47),(-0.3,47),(-1,47),(1.6,49.7),(1.6,50.3),(1.6,52),(3.3,47),(4,47),(-2,43.5),(-2,44.5),(-4,43.5),(-4,46)]:
    p=W(u,v); r=[]
    for k,b in B.items():
        h=b.ray_cast(Vector((p.x,p.y,170)),Vector((0,0,-1)),40); r.append('%s %s'%(k,'%.2f'%h[0].z if h[0] else '-'))
    print('PT',u,v,' | '.join(r))
