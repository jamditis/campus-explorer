# Dickson Hall colours to the photos (sbx-cemid), a delta on ws435b.
# Refs: ce-refs/campus-refs/dickson-hall (commons-dickson-hall-with-university-hall-behind, montclarion-entrance-
# with-dickson-hall-lettering, montclarion-second-entrance-bay). Sampled sRGB: buff brick in sun ~212,157,109, in
# shade ~151,111,93; terracotta square tile only on the entrance bays and small accent squares; bronze-gold
# DICKSON HALL letters; grey-green window frames and spandrel panels; slate/grey-green steel arch.
# In the viewer the walls read dark brown, the letters, arch and frames black. Colours only, plus one slot swap:
# the main window frames used Feliciano's maroon frame material. No geometry, no new material unless a material
# is shared with another rendered building (then Dickson gets its own copy; none is on ws435b). Values are tones matched by eye: UNVERIFIED.
import bpy

def is_dk(o):
    return "Dickson" in o.name

def users_of(m):
    return [o for o in bpy.data.objects if o.type == "MESH" and any(s.material == m for s in o.material_slots)]

def own(mn):
    """The material to edit for Dickson: itself if only Dickson uses it, else a Dickson-only copy."""
    m = bpy.data.materials[mn]
    us = users_of(m)
    other = [o for o in us if not is_dk(o) and not o.hide_render]  # hidden objects never export
    if not other:
        return m
    c = m.copy()
    c.name = mn[:44] + "_Dickson_UNVERIFIED"
    for o in us:
        if is_dk(o):
            for s in o.material_slots:
                if s.material == m:
                    s.material = c
    print("FDT copied", mn, "->", c.name, "(other users %d)" % len(other))
    return c

def bsdf(m):
    return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")

def flat(mn, rgb, metal=None, rough=None):
    m = own(mn)
    b = bsdf(m)
    b.inputs["Base Color"].default_value = (*rgb, 1)
    if metal is not None:
        b.inputs["Metallic"].default_value = metal
    if rough is not None and not b.inputs["Roughness"].is_linked:
        b.inputs["Roughness"].default_value = rough
    m.diffuse_color = (*rgb, 1)
    print("FDT flat", m.name, rgb)

def brick(mn, c1, c2, mortar, export):
    m = own(mn)
    t = next(n for n in m.node_tree.nodes if n.type == "TEX_BRICK")
    t.inputs["Color1"].default_value = (*c1, 1)
    t.inputs["Color2"].default_value = (*c2, 1)
    t.inputs["Mortar"].default_value = (*mortar, 1)
    m.diffuse_color = (*export, 1)
    print("FDT brick", m.name, "mean", tuple(round((a + b + c) / 3, 3) for a, b, c in zip(c1, c2, mortar)))

# buff brick: export ~ linear (0.52, 0.27, 0.11) = sRGB ~191,142,94 (golden tan; the viewer's sun lifts it)
# The exporter averages brick and mortar 1:1:1, so the bricks run more saturated than the average and the mortar
# stays light grey-tan (photo) to keep the coursing. QB: export = mean * 0.934 (12% multiply by noise 0.45).
BR1, BR2, MORTAR = (0.58, 0.25, 0.075), (0.52, 0.23, 0.065), (0.46, 0.36, 0.25)
brick("QB_Dickson_brick_no_shader_windows_UNVERIFIED", BR1, BR2, MORTAR, (0.486, 0.262, 0.121))
brick("North_Dickson_brick_buff_plain", BR1, BR2, MORTAR, (0.52, 0.28, 0.13))
# window surround brick in the east window units: one unlinked colour in a mix
m = own("Dickson_Brick_Buff")
for n in m.node_tree.nodes:
    if n.type in ("MIX", "MIX_RGB"):
        for i in n.inputs:
            if i.type == "RGBA" and not i.is_linked and abs(i.default_value[0] - 0.45) < 0.01:
                i.default_value = (0.55, 0.29, 0.115, 1)
m.diffuse_color = (0.52, 0.27, 0.11, 1)
print("FDT mix", m.name)
flat("North_Dickson_brick_reveal_plain", (0.40, 0.21, 0.085))
flat("PV2_reveal_buff_UNVERIFIED", (0.50, 0.30, 0.14))
# terracotta square tile of the entrance bays and accent squares
brick("North_Dickson_brick_red_accent", (0.30, 0.075, 0.04), (0.26, 0.065, 0.035), (0.30, 0.16, 0.10), (0.287, 0.10, 0.058))
# bronze-gold letters, grey-green steel
flat("North_Dickson_letters_darkmetal", (0.42, 0.26, 0.07), metal=0.7, rough=0.35)
flat("North_Dickson_arch_steel_charcoal", (0.10, 0.115, 0.105), metal=0.4)
GREEN = (0.12, 0.20, 0.15)
flat("Window_Frame_DarkGreen_Dickson", GREEN, metal=0.3)
flat("North_Dickson_frame_greengrey", GREEN, metal=0.3)
flat("Window_Panel_Sage_Dickson", (0.16, 0.25, 0.19), metal=0.2)
# the main window frames wore Feliciano's maroon: give them Dickson's grey-green
maroon = bpy.data.materials["Window_Frame_Maroon_Feliciano"]
green = bpy.data.materials["Window_Frame_DarkGreen_Dickson"]
for on in ("PU_Dickson_window_frames_UNVERIFIED", "PX_Dickson_fullheight_toprow_windows_UNVERIFIED"):
    o = bpy.data.objects[on]
    for s in o.material_slots:
        if s.material == maroon:
            s.material = green
            print("FDT slot", on, "maroon -> grey-green")
print("FDT maroon users left", maroon.users, [o.name[:40] for o in users_of(maroon)][:6])

# The "slanted row": PX top-row window units (UNVERIFIED). Those below the wing level (sills 142.4-145.5) stand on
# the y~101 and y~147 planes inside the low east block, not on an outside face, and are seen edge-on from the lawn
# as a row of slanted outlines; those on the wing's east-facing upper wall read as empty outlines above the roof.
# The photos show two window rows under the roofline and nothing above. Keep only the units on the wing's outer
# north face (y > 157.5); remove the rest with their blinds.
import bmesh
CUT_Z = 146.0
KEEP_Y = 157.5
for on in ("PX_Dickson_fullheight_toprow_windows_UNVERIFIED", "PX_Dickson_toprow_blinds_curtains_UNVERIFIED"):
    o = bpy.data.objects[on]
    mw = o.matrix_world
    bm = bmesh.new()
    bm.from_mesh(o.data)
    kill = [f for f in bm.faces if (mw @ f.calc_center_median()).z < CUT_Z or (mw @ f.calc_center_median()).y < KEEP_Y]
    n0 = len(bm.faces)
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()
    print("FDT cut", on, "faces", n0, "->", len(o.data.polygons))

# The wing's east face above the low east block (x ~ -159, y 101-157): window units (UNVERIFIED) from z 137.8 to
# 149.8, the lower ones cut by the low roof (145.3), the upper ones reading as empty outlines over the roof.
# Not in the photos; plain brick there. Removes every window-unit face centred on that face.
FACE_X = (-161.0, -158.3)
FACE_Y = (100.5, 158.0)
for on in ("PU_Dickson_window_frames_UNVERIFIED", "PV2_Dickson_window_reveals_glass_UNVERIFIED",
           "PW_Dickson_window_blinds_curtains_UNVERIFIED", "PW_Dickson_sill_drip_stains_UNVERIFIED",
           "PX_Dickson_fullheight_toprow_windows_UNVERIFIED", "PX_Dickson_toprow_blinds_curtains_UNVERIFIED"):
    o = bpy.data.objects[on]
    mw = o.matrix_world
    bm = bmesh.new()
    bm.from_mesh(o.data)
    kill = []
    for f in bm.faces:
        c = mw @ f.calc_center_median()
        if FACE_X[0] <= c.x <= FACE_X[1] and FACE_Y[0] <= c.y <= FACE_Y[1]:
            kill.append(f)
    n0 = len(bm.faces)
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()
    print("FDT wing-east", on, "faces", n0, "->", len(o.data.polygons))
