# ws439 (sbx-cebase): MSU_Clay_Tile_Red builds its colour from a noise chain, which the export flattens to 0.45 grey,
# so every roof that used it showed grey on the web (t_-2_5 on main; the Kasser roofs in #545's first head). Its base
# colour becomes the plain clay red that the steep tile faces use (CM_roof_tile_plain_red), so every user exports red.
# tools/web-export/check_rooftile.mjs fails an export that ships a grey roof tile.
import bpy
def _f439g():
    tag = 'F439G'
    m = bpy.data.materials.get('MSU_Clay_Tile_Red')
    if m is None:
        raise SystemExit(tag + ' missing MSU_Clay_Tile_Red')
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    for ln in list(b.inputs['Base Color'].links):
        m.node_tree.links.remove(ln)
    b.inputs['Base Color'].default_value = (0.40, 0.11, 0.06, 1.0)
    m.diffuse_color = (0.40, 0.11, 0.06, 1.0)
    print(tag, 'MSU_Clay_Tile_Red plain clay red, users', m.users)
_f439g()
