# ws440 (sbx-cebase): one clay for every plain roof tile. The shared fronts.py roof_tile() clay is (0.41, 0.13, 0.068)
# (coordinator, 9:06; the earlier (0.82, 0.42, 0.36) came out pink). ws439's steep-face plain red and the plain
# MSU_Clay_Tile_Red take the same value, so Schmitt and the old MSU_Clay_Tile_Red users match the rebuilt buildings.
import bpy
def _f440h():
    tag = 'F440H'; clay = (0.41, 0.13, 0.068, 1.0); n = 0
    for name in ('CM_roof_tile_plain_red', 'MSU_Clay_Tile_Red'):
        m = bpy.data.materials.get(name)
        if m is None:  # ws439's steep-face red exists only where a steep tile face used it (none saved in ws439c)
            if name == 'MSU_Clay_Tile_Red':
                raise SystemExit(tag + ' missing ' + name)
            continue
        b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
        if b.inputs['Base Color'].is_linked:
            raise SystemExit(tag + ' base colour linked on ' + name)
        b.inputs['Base Color'].default_value = clay; m.diffuse_color = clay; n += m.users
    print(tag, 'clay', clay[:3], 'users', n)
_f440h()
