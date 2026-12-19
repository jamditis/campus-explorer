# cm_roof_plain_materials.py (sbx-cemid): close the class "roof material that picks its look per face in Blender".
# Eave_tile_top_soffit_under (picks tile/soffit by view direction) and Roof_tile_or_membrane (picks tile/membrane
# by slope), with their __kasser_cg, __life_ws401 and WS388_* copies, bake to the wrong colour on export: Schmitt's
# tile mansard came out white, Calcia's sloped edges came out as loose orange tile. Give every face a plain material:
#   flat (normal z > 0.97)           -> plain roof membrane (deck grey)
#   sloped (0.2 < z <= 0.97)         -> clay tile or membrane, per building (SLOPE below; photos and viewer sheets)
#   underside (z < -0.2)             -> plain light soffit, unless open sky is above it (flipped roof face)
#   vertical                         -> dark fascia on tile buildings, plain membrane on flat ones
#   small modelled tile pieces (gable tiles, caps, hip roofs, portico and pavilion roofs): tile on every face but undersides
# Afterwards no face uses a CLASS material. Run after cm_feliciano_eaves.py (it removes PN_Feliciano_eaves).
import bpy
from collections import Counter

CLASS = {"Eave_tile_top_soffit_under", "Eave_tile_top_soffit_under__kasser_cg", "Roof_tile_or_membrane",
         "Roof_tile_or_membrane__kasser_cg", "Roof_tile_or_membrane__life_ws401",
         "WS388_Eave_tile_top_soffit_under_eave_no_flatmask", "WS388_Roof_tile_or_membrane_eave_no_flatmask"}
TILE = bpy.data.materials["PI_Feliciano_roof_tile_forced_UNVERIFIED"]

def plain(name, src, k):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials[src].copy(); m.name = name
        for n in m.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED' and not n.inputs['Base Color'].is_linked:
                c = n.inputs['Base Color'].default_value; n.inputs['Base Color'].default_value = (c[0] * k, c[1] * k, c[2] * k, c[3])
        m.diffuse_color = tuple(x * k for x in m.diffuse_color[:3]) + (1,)
    return m
# deck grey: the light membrane darkened to the deck seen beside it (Calcia render: deck ~150/255, light ~230/255)
MEMB = plain("CM_roof_membrane_plain_UNVERIFIED", "OG_roof_membrane_light_grey_UNVERIFIED", (150 / 230) ** 2.2)
SOFF = bpy.data.materials["Stucco_plain_white"]
FASC = bpy.data.materials["Eave_fascia_dark_wood"]
# PI_Feliciano_roof_tile_forced fades out of its tile on steep faces (a normal-z range in its nodes): Schmitt's
# mansard rendered white with it. Steep tile slopes (normal z < STEEP) get the plain clay colour instead.
# MSU_Clay_Tile_Red exports grey (its colour is a noise chain): steep tile faces take a plain red of the clay tile.
CLAY = bpy.data.materials.get("CM_roof_tile_plain_red")
if CLAY is None:
    CLAY = bpy.data.materials.new("CM_roof_tile_plain_red"); CLAY.use_nodes = True
    _b = next(n for n in CLAY.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    _b.inputs['Base Color'].default_value = (0.40, 0.11, 0.06, 1.0); _b.inputs['Roughness'].default_value = 0.8
    CLAY.diffuse_color = (0.40, 0.11, 0.06, 1.0)
STEEP = 0.7
# Coordinator ruling on #545: only Schmitt and Calcia change now; every other roof keeps its exported look, and
# Life Hall comes later with its two tiled pavilions.
ONLY = {"Schmitt Hall roof (LiDAR)", "Calcia Hall roof (LiDAR)"}

# sloped faces, per building. tile: the photo or the viewer sheet shows a clay tile slope; membrane: a flat roof
# whose sloped faces are LiDAR edges (they showed as loose orange patches).
SLOPE = {
    "Schmitt Hall roof (LiDAR)": TILE,                 # photo: tall tile mansard (ce-refs schmitt-hall)
    "Life Hall roof (LiDAR)": TILE,                    # viewer sheet life_r45: tile ring
    "School of Communication and Media roof (LiDAR)": TILE,  # viewer sheet life_r45/memorial_r45: tile ring
    "Susan A. Cole Hall roof (LiDAR)": TILE,           # viewer sheet cole_r45: tile roof
    "Center for Computing and Information Science roof (LiDAR)": TILE,  # viewer: tile ring
    "Morehead Hall roof (LiDAR)": TILE,
    "Calcia Hall roof (LiDAR)": MEMB,                  # flat; coordinator: loose tiles belong to no roof
    "Dickson Hall roof (LiDAR)": MEMB,
    "Speech Building roof (LiDAR, ws410 step lines UNVERIFIED)": MEMB,  # coordinator: no photo, reads flat grey
    "Freeman Hall roof (LiDAR)": MEMB,
    "Gilbreth House roof (LiDAR)": MEMB,
    "1286 Valley Road roof (LiDAR)": MEMB,
    "Memorial Auditorium roof (LiDAR levels, blocks UNVERIFIED)": MEMB,
    "Alexander Kasser Theater roof (LiDAR)": MEMB,
}
def piece(ob):
    return ob.name not in SLOPE and any(w in ob.name.lower() for w in ("tile", "gable", "hip", "portico", "pavilion", "eave", "cap"))
def slope_mat(ob):
    return SLOPE.get(ob.name, TILE if piece(ob) else MEMB)

from mathutils import Vector
DG = bpy.context.evaluated_depsgraph_get(); SC = bpy.context.scene
def open_sky(c):
    # a downward face with nothing above it is a roof face whose normal is flipped (Schmitt's mansard, Life Hall)
    return not SC.ray_cast(DG, c + Vector((0, 0, 0.05)), Vector((0, 0, 1)), distance=60)[0]
report = Counter(); left = []
for ob in bpy.data.objects:
    if ob.type != 'MESH' or ob.hide_render or ob.name not in ONLY: continue
    me = ob.data
    cls = {i for i, m in enumerate(me.materials) if m and m.name in CLASS}
    if not cls: continue
    names = [m.name if m else None for m in me.materials]
    def slot(m):
        if m.name not in names:
            me.materials.append(m); names.append(m.name)
        return names.index(m.name)
    R = ob.matrix_world.to_3x3(); sm = slope_mat(ob); pc = piece(ob)
    side = FASC if sm is TILE else MEMB
    for p in me.polygons:
        if p.material_index not in cls: continue
        nz = (R @ p.normal).normalized().z
        if nz < -0.2 and open_sky(ob.matrix_world @ p.center): nz = -nz
        if nz < -0.2: m = SOFF
        elif pc: m = TILE
        else: m = MEMB if nz > 0.97 else sm if nz > 0.2 else side
        if m is TILE and nz < STEEP: m = CLAY
        p.material_index = slot(m); report[(ob.name[:60], m.name[:26])] += 1
    me.update()
for (o, m), n in sorted(report.items()): print("FCMPLAIN", n, "|", o, "|", m)
for ob in bpy.data.objects:
    if ob.type == 'MESH' and not ob.hide_render:
        used = {ob.data.materials[p.material_index].name for p in ob.data.polygons if ob.data.materials and ob.data.materials[p.material_index]}
        if used & CLASS: left.append(ob.name)
print("FCMPLAIN faces", sum(report.values()), "objects", len({o for o, _ in report}), "still using a class material:", left)
