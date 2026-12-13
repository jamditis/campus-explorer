# ws386 insp386b (read-only): vertex lists near the north eave corners.
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
def dump(name,f):
    ob=bpy.data.objects[name]; mw=ob.matrix_world
    for vt in ob.data.vertices:
        u,v,z=uvz(mw@vt.co)
        if f(u,v,z): print('INSP386B %s %d u %.3f v %.3f z %.3f'%(name[:6],vt.index,u,v,z),flush=True)
dump('WS374_CCIS_high_block_E_roof_slope_hip_LIDAR_UNVERIFIED',lambda u,v,z: v>52)
dump('WS381_CCIS_high_block_NE_hip_ridge_cap_UNVERIFIED',lambda u,v,z: True)
dump('QF_CCIS_windows_red_frames_spandrels_brackets_photo',lambda u,v,z: 56.6<v<59 and -6<u<19.5 and 152.5<z<157)
dump('WS383_CCIS_N_eave_W_of_step_tile_overhang_fascia_UNVERIFIED',lambda u,v,z: True)
dump('WS385_CCIS_high_block_W_eave_soffit_brackets_UNVERIFIED',lambda u,v,z: v>56.3)
dump('WS378_CCIS_high_block_N_hip_step_u3_LIDAR_UNVERIFIED',lambda u,v,z: v>56.6)
dump('WS375_CCIS_high_block_eave_trim_hip_cheek_UNVERIFIED',lambda u,v,z: v>56.0)
