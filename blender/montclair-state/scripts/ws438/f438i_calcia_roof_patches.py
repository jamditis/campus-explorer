# cm_calcia_roof_patches.py (sbx-cemid): "Calcia Hall roof (LiDAR)" uses Roof_tile_or_membrane, which draws clay
# tile on sloped faces. Its 218 sloped faces sit along the parapet as loose orange tile patches that belong to no
# roof. Give them a plain membrane in the deck's grey (no holes: deleting them would open the shell). Calcia's deck is flat.
import bpy
ob = bpy.data.objects["Calcia Hall roof (LiDAR)"]
# a copy of the light membrane, darkened to the deck grey seen beside it (render: deck ~150/255 vs band ~230/255)
MEM = bpy.data.materials.get("CM_Calcia_deck_membrane_UNVERIFIED")
if MEM is None:
    MEM = bpy.data.materials["OG_roof_membrane_light_grey_UNVERIFIED"].copy(); MEM.name = "CM_Calcia_deck_membrane_UNVERIFIED"
    K = (150 / 230) ** 2.2
    for n in MEM.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED' and not n.inputs['Base Color'].is_linked:
            c = n.inputs['Base Color'].default_value; n.inputs['Base Color'].default_value = (c[0] * K, c[1] * K, c[2] * K, c[3])
    MEM.diffuse_color = tuple(x * K for x in MEM.diffuse_color[:3]) + (1,)
me = ob.data
if MEM.name not in [m.name for m in me.materials if m]:
    me.materials.append(MEM)
mi = [m.name if m else None for m in me.materials].index(MEM.name)
R = ob.matrix_world.to_3x3()
n = 0
for p in me.polygons:
    m = me.materials[p.material_index]
    if m and m.name == "Roof_tile_or_membrane" and 0.2 < (R @ p.normal).normalized().z <= 0.97:
        p.material_index = mi; n += 1
me.update()
print("FCMCAL sloped tile faces to membrane", n)
