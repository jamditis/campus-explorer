# ws438 (sbx-cebase): the Kasser Theater's tower cap (maroon metal since ws436/S15) glared pale pink in the sun: its
# material Kasser_window_frame_maroon_cj had roughness 0.45. It takes the clay roofs' matte look (roughness 0.8, the
# level the tile roofs read at). The cap shares this material with the tower window frames; matte frames read right too.
import bpy
def _f438e():
    m = bpy.data.materials.get('Kasser_window_frame_maroon_cj')
    if m is None:
        raise SystemExit('F438E missing Kasser_window_frame_maroon_cj')
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    if b.inputs['Roughness'].is_linked:
        raise SystemExit('F438E roughness linked')
    b.inputs['Roughness'].default_value = 0.8
    if 'Specular IOR Level' in b.inputs:
        b.inputs['Specular IOR Level'].default_value = 0.3
    m.roughness = 0.8
    print('F438E Kasser cap roughness 0.8, users', m.users)
_f438e()
