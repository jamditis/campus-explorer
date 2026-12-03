# ws307 f307c (merge208 CHAIN, on ws307b): Codex P1 on #364 - the ws307 object names were longer than Blender's 63-char limit, so
# the UNVERIFIED marker was cut off. Rename the eight objects (and their meshes) to short names that keep _UNVERIFIED.
# (f307a/f307b now create these names directly.)
import bpy
TAG='F307C'; OB=bpy.data.objects
REN={'WS307_Kasser_ramp_landing_W_guard_diagonal_maroon_PHOTO01_JOE20':'WS307_Kasser_landing_W_guard_diag_maroon_PH01_UNVERIFIED',
     'WS307_Kasser_ramp_landing_E_guard_diagonal_maroon_PHOTO01_JOE20':'WS307_Kasser_landing_E_guard_diag_maroon_PH01_UNVERIFIED',
     'WS307_Cole_wing_cupola_W_octagonal_PHOTO04_JOE20261203_UNVERIFI':'WS307_Cole_wing_cupola_W_octagon_PH04_UNVERIFIED',
     'WS307_Cole_wing_cupola_E_octagonal_PHOTO04_JOE20261203_UNVERIFI':'WS307_Cole_wing_cupola_E_octagon_PH04_UNVERIFIED'}
for k in range(4): REN['WS307_Cole_arcade_cafe_table_%d_3chairs_black_PHOTO03_JOE2026120'%k]='WS307_Cole_arcade_cafe_table_%d_black_PH03_UNVERIFIED_pos'%k
for a,b in REN.items():
    o=OB[a]; assert len(b)<=63 and b not in OB, b
    o.name=b; o.data.name=b; assert o.name==b
    print(TAG,a,'->',b)
