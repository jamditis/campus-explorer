# ws369 insp369b (read-only): heights across the new west edge in ws369b
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def W(u,v): return O+U*u+V*v
B={}
for k,n in {'L':'Center for Computing and Information Science roof (LiDAR)','H':'WS368_CCIS_N_end_hip_tile_ORTHO_UNVERIFIED','D':'WS365_CCIS_flat_roof_deck_ORTHO_UNVERIFIED','N':'WS368_CCIS_deck_north_end_ORTHO_UNVERIFIED','P':'WS369_CCIS_deck_W_edge_parapet_coping_LIDAR_UNVERIFIED'}.items():
    o=bpy.data.objects[n]; bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); B[k]=BVHTree.FromBMesh(bm); bm.free()
    print('OBJ',k,len(o.data.polygons),[c.name for c in o.users_collection])
for v in [27,30,33,36,40,44,47,49,51]:
    r=[]
    for u in [-3,-1.5,-0.5,0,0.2,0.29,0.35,0.6,1.0]:
        p=W(u,v); s=[]
        for k,b in B.items():
            h=b.ray_cast(Vector((p.x,p.y,170)),Vector((0,0,-1)),40)
            if h[0]: s.append('%s%.2f'%(k,h[0].z))
        r.append('u%.2f[%s]'%(u,' '.join(s)))
    print('V',v,' '.join(r))
