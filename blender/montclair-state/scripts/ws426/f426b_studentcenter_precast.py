"""Student Center: its precast walls read as one clean white finish, as in the photos.

sbx-cenorth, Dec. 19, 2026 (brief: "if it doesn't look like the right building, change it").
The three precast materials of the Student Center shell (walls, entry piers, pier joints) had node
trees that exported as a 0.66 grey with the viewer's coarse concrete grain, so the building read
as grey-brown chipboard. The real building (refs student-center/msu-main-entrance-frontal-*.jpg)
is smooth white precast. Each material becomes one plain Principled BSDF (no images, so nothing
for published_colours to restore) and is renamed with "stucco" so the export files it under
plaster: the viewer keeps its own colour and lays only a faint grain on it.
Colour and roughness are by eye from the photos (UNVERIFIED).

The same hand-off closes the south entrance doorway (ws285), which only the Student Center's rough
interior (removed with it, branch sbx-cenorth/close-rough-interiors) filled with a door: one dark glass
pane 0.25 m inside the entry glazing, wider than the opening, so it shows only through the doorway.
"""
import bpy
import bmesh
from mathutils import Vector

TAG = "FNORTH1"
WHITE = (0.80, 0.79, 0.75, 1.0)  # linear; white precast in daylight, a shade under the stucco of Mission halls
MATS = {
    "RZ2_North_SC_precast_ribbed_white": "SC_precast_white_stucco_finish_UNVERIFIED",
    "RZ2_North_SC_precast_white_plain": "SC_precast_white_stucco_plain_UNVERIFIED",
    "RZ2_North_SC_precast_pier_joints": "SC_precast_white_stucco_piers_UNVERIFIED",
}

missing = [n for n in MATS if n not in bpy.data.materials]
if missing:
    raise SystemExit(TAG + " missing materials: " + ", ".join(missing))

done = []
for old, new in MATS.items():
    m = bpy.data.materials[old]
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = WHITE
    bsdf.inputs["Roughness"].default_value = 0.8
    bsdf.inputs["Metallic"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    m.diffuse_color = WHITE
    m.name = new
    done.append(new)
print(TAG, "rebuilt", len(done), "Student Center precast materials as plain white:", ", ".join(done))

# South doorway pane. Doorway centre (-7.25, 291.96) and level 140.78..143.2 from the removed interior's
# entrance and the entry object's jambs; the entry facade runs along (0.892, -0.452).
ENTRY = "SC entry: piers + recessed glass + band"
if not any(o.name.startswith(ENTRY) for o in bpy.data.objects):
    raise SystemExit(TAG + " missing object: " + ENTRY)
GLASS = "North_SC_glass_dark_tint"
if GLASS not in bpy.data.materials:
    raise SystemExit(TAG + " missing material: " + GLASS)
d = Vector((0.892, -0.452, 0.0)).normalized()
inward = Vector((-d.y, d.x, 0.0))
if inward.y < 0:
    inward = -inward
c = Vector((-7.25, 291.96, 0.0)) + inward * 0.25
z0, z1, half = 140.78, 143.35, 1.15
me = bpy.data.meshes.new("SC_S_entry_door_pane_UNVERIFIED")
bm = bmesh.new()
vs = [bm.verts.new((c + d * s * half).to_tuple()[:2] + (z,)) for s, z in ((-1, z0), (1, z0), (1, z1), (-1, z1))]
bm.faces.new(vs)
bm.to_mesh(me); bm.free()
me.materials.append(bpy.data.materials[GLASS])
ob = bpy.data.objects.new("SC_S_entry_door_pane_UNVERIFIED", me)
entry = next(o for o in bpy.data.objects if o.name.startswith(ENTRY))
for col in entry.users_collection:
    col.objects.link(ob)
print(TAG, "closed the south entrance doorway with", ob.name)
