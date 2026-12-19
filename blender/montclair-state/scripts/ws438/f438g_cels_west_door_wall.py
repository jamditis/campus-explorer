# ws438 (sbx-cebase): the CELS west door pane (CELS_entry_W_pane_UNVERIFIED, one 0.9 x 2.45 m face) sat half behind
# the two ground-floor windows beside it, so it read as a door cut through them. It is walled over: the face takes the
# light masonry of the window reveals around it (CELS_win_reveal_light_masonry). The windows stay whole. No faces
# added, no new material.
import bpy
def _f438g():
    tag = 'F438G'
    o = bpy.data.objects.get('CELS_entry_W_pane_UNVERIFIED')
    m = bpy.data.materials.get('CELS_win_reveal_light_masonry')
    if o is None or m is None or len(o.data.polygons) != 1:
        raise SystemExit(tag + ' missing pane or masonry, or the pane is not one face')
    if o.data.users > 1:
        o.data = o.data.copy()
    o.data.materials.clear(); o.data.materials.append(m)
    o.data.polygons[0].material_index = 0
    o.data.update()
    print(tag, 'west door pane walled over with', m.name)
_f438g()
