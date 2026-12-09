import bpy, numpy as np
out={}
for n in ['WF_east_dorm_LiDAR_terrain_patch_UNVERIFIED','WS230_NE_east_gap_fill_3DEP_UNVERIFIED','WN_south_wood_LiDAR_patch_ext_UNVERIFIED','WJ_south_gully_LiDAR_patch_ext_UNVERIFIED','WS60_terrain_edge_apron_LiDAR_to_skirt']:
    o=bpy.data.objects[n]; me=o.data
    co=np.array([tuple(o.matrix_world@v.co) for v in me.vertices],np.float64)
    fl=[list(p.vertices) for p in me.polygons]
    k=n.split('_')[0]+'_'+n.split('_')[1]
    out[k+'_v']=co; out[k+'_f']=np.array([f+[-1]*(8-len(f)) for f in fl if len(f)<=8],np.int64)
    print('DUMP',n,k,len(co),len(fl),flush=True)
np.savez('/tmp/dump343.npz',**out)
