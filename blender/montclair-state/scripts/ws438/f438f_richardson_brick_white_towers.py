# ws438 (sbx-cebase): Richardson Hall's brick is a lighter orange-brown (about sRGB 175,115,80, linear 0.43,0.17,0.08)
# and its corner towers are white, as in the reference photos of the south and east faces. The export reads a Brick
# texture as the mean of its three colours mixed with 0.45 grey by the noise share (cm_richardson), so the colours
# below land the export on the target. The band over the ground floor stays the brick colour. The towers' grey
# precast texture is unlinked: they read as plain white render.
import bpy
def _f438f():
    tag = 'F438F'
    m = bpy.data.materials['QP_Richardson_brick_brown_UNVERIFIED']
    nt = m.node_tree
    br = [n for n in nt.nodes if n.type == 'TEX_BRICK']
    mx = [n for n in nt.nodes if n.type == 'MIX' and n.blend_type == 'MULTIPLY']
    if len(br) != 1 or len(mx) != 1:
        raise SystemExit(tag + ' unexpected brick node tree')
    br = br[0]; fac = [i for i in mx[0].inputs if i.enabled][0].default_value
    br.inputs['Color1'].default_value = (0.45, 0.145, 0.035, 1.0)
    br.inputs['Color2'].default_value = (0.39, 0.125, 0.030, 1.0)
    br.inputs['Mortar'].default_value = (0.44, 0.13, 0.025, 1.0)
    avg = [sum(br.inputs[k].default_value[i] for k in ('Color1', 'Color2', 'Mortar')) / 3 for i in range(3)]
    exp = tuple(round(avg[i] * (1 - fac) + 0.45 * fac, 3) for i in range(3))
    m.diffuse_color = exp + (1.0,)
    def base(name, rgb):
        mm = bpy.data.materials[name]
        bs = next(n for n in mm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        for ln in list(bs.inputs['Base Color'].links):  # the towers' precast texture read grey: plain white
            mm.node_tree.links.remove(ln)
        bs.inputs['Base Color'].default_value = rgb + (1.0,)
        mm.diffuse_color = rgb + (1.0,)
    base('QP_Richardson_precast_band_brown', exp)
    base('QR_Richardson_tower_precast_UNVERIFIED', (0.80, 0.79, 0.76))
    print(tag, 'brick export estimate', exp, 'towers white')
_f438f()
