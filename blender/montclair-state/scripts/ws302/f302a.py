# ws302 f302a (#347): the Red Hawk Deck drive apron's vertical side skirts (KX_drive_apron polys with
# KY_safety_yellow_paint_UNVERIFIED, 14 faces, z 121.4 up to the apron edge) stand up to 0.71 m above the WS68 ground on
# the W side, so a yellow triangle shows from the College Ave walk; ws217 also carried the paint onto 25 W-facing curb faces
# of the WS215 SE walk. No photo shows yellow on either face (UNVERIFIED since ws213/ws217), so the skirts take the apron's
# own concrete and the walk's curb faces the walk's concrete. Only near-vertical faces (|nz| < 0.5) change; no geometry moves.
import bpy
DIR='/workspace/nj-scenes/montclair-state/'
Y='KY_safety_yellow_paint_UNVERIFIED'
TGT={'KX_drive_apron (UNVERIFIED depth/finish)':'KX_drive_concrete','WS215_RHD_SE_core_street_level_sidewalk_streetview2021_UNVERIFI':'Kasser_apron_concrete_cm'}
for on,mn in TGT.items():
    o=bpy.data.objects[on]; mats=[s.material.name if s.material else '' for s in o.material_slots]
    yi=mats.index(Y); ti=mats.index(mn); n=0
    for p in o.data.polygons:
        if p.material_index==yi and abs((o.matrix_world.to_3x3()@p.normal).normalized().z)<0.5: p.material_index=ti; n+=1
    left=sum(1 for p in o.data.polygons if p.material_index==yi)
    print('F302A',on,'faces ->',mn,n,'yellow faces left',left)
    o.data.update()
m=bpy.data.materials.get(Y); print('F302A yellow material users',m.users if m else None)
bpy.ops.wm.save_as_mainfile(filepath=DIR+'montclair_state_ws302a.blend',compress=True,copy=True); print('F302A SAVED')
