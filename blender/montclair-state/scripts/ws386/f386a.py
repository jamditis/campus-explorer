# ws386 f386a: CCIS high block north eave made deeper, brackets lengthened to match. The architect's Oct 2018 exterior photos
# (refs/cch_mallory/, never committed) show deep CCIS eaves (~1 m or more) with dark red fascia, soffit and brackets; the model's
# north eave reached only v 57.20 (fascia outer face) from the wall at v ~56.55 (~0.65 m to the fascia, ~0.45 m of soffit), while the
# west eave is ~1.1 m deep. Change: every eave vertex outside v 56.95 (tile edge, fascia, soffit outer edge, step cheek end, NW corner
# end piece) moves out D = 0.45 m in v at the same height, so the fascia outer face is at v 57.65 (~1.1 m from the wall, like the west
# eave). Tile edge heights are kept, so the last bay of the north slope flattens slightly (WS374: 0.46 -> 0.40 over v 54.5..57.65).
# North brackets (WS384, u < 17.2) stretch in v about v 56.6 so their fronts stay at the soffit's outer edge. The NE hip cap (WS381)
# shears in v about v 52.0 so it stays on the hip line to the moved NE corner. The WS383 west end at the NW corner widens to u -4.82
# to meet the west fascia line; the WS385 west fascia board's north end is carried to the new north fascia inner face (v 57.48).
# UNVERIFIED: no photo of the north eave; depth chosen to match the west eave and the photos of other CCIS eaves.
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
def W(u,v,z): return O+U*u+V*v+Vector((0,0,z))
D=0.45; K=(57.03+D-56.6)/(57.03-56.6); S=(57.2+D-52.0)/(57.2-52.0)
def edit(name,fn,only=None):
    ob=bpy.data.objects[name]; mw=ob.matrix_world; mi=mw.inverted(); me=ob.data; n=0
    for vt in me.vertices:
        if only is not None and vt.index not in only: continue
        u,v,z=uvz(mw@vt.co)
        if not (-6<u<19.5 and 152.5<z<158): continue
        r=fn(u,v,z)
        if r is None: continue
        vt.co=mi@W(*r); n+=1
    me.update(); print('F386A %s moved %d'%(name[:40],n),flush=True)
rigid=lambda u,v,z: (u,v+D,z) if 56.95<v<57.25 else None
for nm in ('WS374_CCIS_high_block_E_roof_slope_hip_LIDAR_UNVERIFIED','WS375_CCIS_high_block_eave_trim_hip_cheek_UNVERIFIED',
           'WS378_CCIS_high_block_N_hip_step_u3_LIDAR_UNVERIFIED'):
    edit(nm,rigid)
edit('QF_CCIS_windows_red_frames_spandrels_brackets_photo',rigid,only={1568,1569,1570,1571})
edit('WS383_CCIS_N_eave_W_of_step_tile_overhang_fascia_UNVERIFIED',lambda u,v,z: ((-4.82 if u<-4.5 else u),v+D,z) if 56.95<v<57.25 else None)
edit('WS385_CCIS_high_block_W_eave_soffit_brackets_UNVERIFIED',lambda u,v,z: (u,57.03+D,z) if 56.85<v<56.95 and u<-4.7 else None)
edit('WS384_CCIS_high_block_eave_brackets_UNVERIFIED',lambda u,v,z: (u,56.6+(v-56.6)*K,z) if 56.6<v<57.1 and u<17.2 else None)
edit('WS381_CCIS_high_block_NE_hip_ridge_cap_UNVERIFIED',lambda u,v,z: (u,52.0+(v-52.0)*S,z) if v>52.0 else None)
