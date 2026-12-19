# CHAIN: Richardson Hall in red-brown brick with red window frames, as in Joe's photo 20261201 (south facade down the
# walk between CCIS and CELS) and the Montclarion entrance photo. The model's brick exported to the viewer as a grey
# brown (0.27, 0.24, 0.22) and its mullions as dark bronze. The web export reads a Brick texture as the mean of its
# three colours and a Noise texture as 0.45 grey, so the brick and mortar colours and the noise share are set to land
# the exported colour on red-brown (about 0.33, 0.19, 0.14 linear). Colours read from the photos by eye: UNVERIFIED.
import bpy

TAG = "FCM_RICHARDSON"
BRICK = "QP_Richardson_brick_brown_UNVERIFIED"
MULL = "QP_Richardson_mullion_bronze"
BAND = "QP_Richardson_precast_band_brown"
miss = [n for n in (BRICK, MULL, BAND) if n not in bpy.data.materials]
if miss:
    raise SystemExit(TAG + " missing " + repr(miss))

m = bpy.data.materials[BRICK]
nt = m.node_tree
br = [n for n in nt.nodes if n.type == "TEX_BRICK"]
mx = [n for n in nt.nodes if n.type == "MIX" and n.blend_type == "MULTIPLY"]
if len(br) != 1 or len(mx) != 1:
    raise SystemExit(TAG + " unexpected brick node tree")
br = br[0]; mx = mx[0]
br.inputs["Color1"].default_value = (0.33, 0.12, 0.06, 1.0)
br.inputs["Color2"].default_value = (0.28, 0.10, 0.05, 1.0)
br.inputs["Mortar"].default_value = (0.32, 0.25, 0.19, 1.0)
fac = [i for i in mx.inputs if i.enabled][0]
fac.default_value = 0.12
avg = [(br.inputs["Color1"].default_value[i] + br.inputs["Color2"].default_value[i] + br.inputs["Mortar"].default_value[i]) / 3 for i in range(3)]
exported = [round(avg[i] * (1 - 0.12) + 0.45 * 0.12, 3) for i in range(3)]
m.diffuse_color = tuple(exported) + (1.0,)

def set_base(name, rgb, metal=None):
    bs = [n for n in bpy.data.materials[name].node_tree.nodes if n.type == "BSDF_PRINCIPLED"][0]
    if bs.inputs["Base Color"].is_linked:
        raise SystemExit(TAG + " base colour linked on " + name)
    bs.inputs["Base Color"].default_value = rgb + (1.0,)
    if metal is not None:
        bs.inputs["Metallic"].default_value = metal
    bpy.data.materials[name].diffuse_color = rgb + (1.0,)
set_base(MULL, (0.22, 0.03, 0.025), metal=0.2)     # painted red frames
set_base(BAND, (0.33, 0.19, 0.14))                  # the cantilevered band over the ground floor is the same brick
print(TAG, "brick export estimate", exported, "users", m.users, "mullion users", bpy.data.materials[MULL].users,
      "band users", bpy.data.materials[BAND].users)
