# sbx-cebase: three stucco materials that should read white or cream were exported at a luminance of about 0.45, so in
# shade they turn charcoal (coordinator, Dec. 19: Partridge's east wall). The campus stucco (Stucco_band_white,
# Arcade_stucco_white_ck, COLE_stucco_plain_bq) exports at 0.79. A sweep of every main tile for plaster materials
# (darkest first) found these three below 0.5 with a white or cream name or photo:
#   WS25_Partridge_stucco_cream_JoePhoto  (0.53, 0.44, 0.41)  Joe's Dec. 1 photo of the east facade: cream stucco
#   North_wall_CELS_stucco_UNVERIFIED     (0.45, 0.45, 0.45)  CELS courtyard photos (2015): pale stucco, red eaves
#   MSU_Stucco_White                      (0.45, 0.45, 0.45)  Children's Center bell-cote, NJ Transit clock tower
# Each gets a flat base colour (the procedural noise that fed Base Color is unlinked; the bump stays), which the exporter
# writes as the factor. Partridge keeps a warmer cream than the white halls. Colours by eye from photos: UNVERIFIED.
import bpy

TAG = "FCB_STUCCO"
TARGET = {
    "WS25_Partridge_stucco_cream_JoePhoto": (0.80, 0.74, 0.62),
    "North_wall_CELS_stucco_UNVERIFIED": (0.80, 0.78, 0.72),
    "MSU_Stucco_White": (0.80, 0.79, 0.75),
}
for name, rgb in TARGET.items():
    m = bpy.data.materials.get(name)
    if m is None or not m.use_nodes:
        raise SystemExit(f"{TAG} ERROR missing {name}")
    bsdf = next((n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"), None)
    if bsdf is None:
        raise SystemExit(f"{TAG} ERROR no Principled BSDF in {name}")
    sock = bsdf.inputs["Base Color"]
    for l in list(sock.links):
        m.node_tree.links.remove(l)
    sock.default_value = (*rgb, 1.0)
    m.diffuse_color = (*rgb, 1.0)
    print(TAG, name, "users", m.users, "->", rgb)
