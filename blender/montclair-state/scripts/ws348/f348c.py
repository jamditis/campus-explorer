# ws348 f348c: WS129 island E curb tapered to 0 cm over its 3 N rings, so at the island's N tip the lawn apron (8-10 cm over the
# WS128 drive, probe348a) met the asphalt with a raw lawn lip. Give those rings the full 14 cm reveal (top = bottom + 0.34 m,
# same as the rest of the curb); the existing end cap closes it. UNVERIFIED nose shape (no photo/ortho of the tip).
import bpy, numpy as np
_o=next(o for o in bpy.data.objects if o.name.startswith('WS129_Chapin_S_lot_island_E_curb'))
_V=_o.data.vertices; _P=np.array([tuple(v.co) for v in _V]); _n=0
for v in _V:
    d=np.hypot(_P[:,0]-v.co.x,_P[:,1]-v.co.y); m=(d<0.005)
    zb=_P[m,2].min()
    if v.co.z>zb+0.01 and v.co.z<zb+0.339:
        v.co.z=zb+0.34; _n+=1
_o.data.update(); print('F348C island curb top verts raised to full reveal',_n,flush=True)
