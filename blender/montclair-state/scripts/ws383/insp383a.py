# ws383 insp383a (read-only): vertices of WS375 east trim, WS380 west cap, WS379 refit tile eave edge, WS378 step faces near the eave,
# WS374 E roof eave edge; to model the west part's eave like the east hip (sloped trim under a tile overhang).
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
def dump(name,box=None,maxf=80):
    o=bpy.data.objects.get(name)
    if not o: print('I383A missing',name); return
    mw=o.matrix_world; me=o.data
    print('I383A OBJ',name,'verts',len(me.vertices),'faces',len(me.polygons),'mats',[m.name if m else None for m in me.materials],'users',me.users,flush=True)
    n=0
    for f in me.polygons:
        c=uvz(mw@f.center)
        if box and not (box[0]<c[0]<box[1] and box[2]<c[1]<box[3]): continue
        vs=[uvz(mw@me.vertices[i].co) for i in f.vertices]
        nn=(mw.to_3x3()@f.normal).normalized()
        print('I383A F %s m%d n(%.2f,%.2f,%.2f) '%(name[:6],f.material_index,nn.dot(U),nn.dot(V),nn.z)+' '.join('(%.2f,%.2f,%.3f)'%v for v in vs),flush=True)
        n+=1
        if n>=maxf: break
dump('WS375_CCIS_high_block_eave_trim_hip_cheek_UNVERIFIED')
dump('WS380_CCIS_N_eave_coping_cap_W_of_step_UNVERIFIED')
dump('WS379_CCIS_high_block_N_hip_W_part_refit_LIDAR_UNVERIFIED',(-6,4,55.3,58))
dump('WS378_CCIS_high_block_N_hip_step_u3_LIDAR_UNVERIFIED',(-6,4,55.6,58))
dump('WS374_CCIS_high_block_E_roof_slope_hip_LIDAR_UNVERIFIED',(3,20,55.8,58))
dump('WS377_CCIS_high_block_roof_well_deck_blocks_LIDAR_UNVERIFIED',(-6,4,55.8,58))
dump('WS368_CCIS_N_end_hip_tile_ORTHO_UNVERIFIED',(-6,4,55.6,58))
