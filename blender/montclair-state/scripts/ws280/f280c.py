# ws280 f280c (merge208 CHAIN, on ws280a): the Balance Kitchen drape material gets its published web colour back.
# The release copy (ws244/strip244_lowmem.py) dropped the ortho image of 'WS134_ortho_Natural2020_drape_8pxm' and fed its base
# colour a stand-in RGB node at the default (0.20, 0.20, 0.18), so the t_-1_-2 export from this release-derived file greyed the
# drape. The published t_-1_-2 (ws251b, Void's file with the ortho image) has it at (0.400, 0.445, 0.402); the RGB node drives
# the base colour directly, so it takes that value (same fix as ws276b for the Sprague roof).
import bpy
TAG = 'F280C'
m = bpy.data.materials['WS134_ortho_Natural2020_drape_8pxm']
N = m.node_tree.nodes
rgb = [n for n in N if n.type == 'RGB']; bsdf = [n for n in N if n.type == 'BSDF_PRINCIPLED']
if len(rgb) != 1 or len(bsdf) != 1 or not bsdf[0].inputs['Base Color'].is_linked or bsdf[0].inputs['Base Color'].links[0].from_node != rgb[0]:
    raise SystemExit(TAG + ' refused: node layout is not one stand-in RGB into the base colour')
old = [round(v, 4) for v in rgb[0].outputs[0].default_value]
rgb[0].outputs[0].default_value = (0.400, 0.445, 0.402, 1.0)
print(TAG, m.name, 'rgb', old, '->', [0.400, 0.445, 0.402, 1.0], flush=True)
