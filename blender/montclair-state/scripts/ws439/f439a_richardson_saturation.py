# ws439 (sbx-cebase): Richardson's brick was about 15 % too saturated in ws438 (coordinator, against the Montclarion
# entrance photo in sun). Same hue and lightness, saturation down 15 %: about sRGB 168,117,87 (linear 0.39,0.18,0.095)
# in the export. The export reads the Brick texture as the mean of its three colours mixed with 0.45 grey by the
# noise share (see ws438/f438f).
import bpy
def _f439a():
    tag = 'F439A'
    m = bpy.data.materials['QP_Richardson_brick_brown_UNVERIFIED']
    br = [n for n in m.node_tree.nodes if n.type == 'TEX_BRICK']
    mx = [n for n in m.node_tree.nodes if n.type == 'MIX' and n.blend_type == 'MULTIPLY']
    if len(br) != 1 or len(mx) != 1:
        raise SystemExit(tag + ' unexpected brick node tree')
    br = br[0]; fac = [i for i in mx[0].inputs if i.enabled][0].default_value
    br.inputs['Color1'].default_value = (0.41, 0.15, 0.050, 1.0)
    br.inputs['Color2'].default_value = (0.36, 0.13, 0.045, 1.0)
    br.inputs['Mortar'].default_value = (0.38, 0.143, 0.046, 1.0)
    avg = [sum(br.inputs[k].default_value[i] for k in ('Color1', 'Color2', 'Mortar')) / 3 for i in range(3)]
    exp = tuple(round(avg[i] * (1 - fac) + 0.45 * fac, 3) for i in range(3))
    m.diffuse_color = exp + (1.0,)
    band = bpy.data.materials['QP_Richardson_precast_band_brown']
    bs = next(n for n in band.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bs.inputs['Base Color'].default_value = exp + (1.0,); band.diffuse_color = exp + (1.0,)
    print(tag, 'brick export estimate', exp)
_f439a()
