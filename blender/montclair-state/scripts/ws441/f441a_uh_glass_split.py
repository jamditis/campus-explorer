# University Hall, last round (hlo-ceuh, Dec. 19, 2026). Run after uh_exterior.py (f440a).
# 1. The shared glass is see-through in the release file, so lawn and walls showed through every window: the
#    building gets its own opaque dark glass, as CCIS has. No triangle is added.
# 2. The web export halves every mesh of more than 12,000 faces, which bent the quatrefoils, the lettering
#    and the wall shading: the building is cut into pieces under that limit, by material first.
import bmesh
import bpy

NAME = "UH_exterior_photo_lidar_UNVERIFIED"
OLD, NEW = "North_Feliciano_glass_dark", "UH_glass_dark_plain"
LIMIT = 11000  # faces; export_web.py halves above 12,000

ob = bpy.data.objects.get(NAME)
if ob is None:
    raise SystemExit("FUH4 object missing: " + NAME)
if NEW in bpy.data.materials or NAME + "_2" in bpy.data.objects:
    raise SystemExit("FUH4 already applied")
me = ob.data
names = [m.name if m else "" for m in me.materials]
if OLD not in names:
    raise SystemExit("FUH4 glass slot missing: " + OLD)

glass = bpy.data.materials.new(NEW)
glass.use_nodes = True
shader = glass.node_tree.nodes["Principled BSDF"]
shader.inputs["Base Color"].default_value = (0.05, 0.06, 0.07, 1)
shader.inputs["Roughness"].default_value = 0.05
me.materials[names.index(OLD)] = glass

# faces by material, then west to east, cut every LIMIT faces; the biggest material goes last
size = {}
for p in me.polygons:
    size[p.material_index] = size.get(p.material_index, 0) + 1
order = sorted(me.polygons, key=lambda p: (size[p.material_index], p.material_index, p.center.x))
piece = {p.index: i // LIMIT for i, p in enumerate(order)}
count, total = max(piece.values()) + 1, len(me.polygons)


def cut(mesh, k):
    """Keep only the faces of piece k, and only the material slots they use."""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if piece[f.index] != k], context="FACES")
    used = sorted({f.material_index for f in bm.faces})
    for f in bm.faces:
        f.material_index = used.index(f.material_index)
    bm.to_mesh(mesh)
    bm.free()
    mats = [mesh.materials[i] for i in used]
    slot = [p.material_index for p in mesh.polygons]
    mesh.materials.clear()
    for m in mats:
        mesh.materials.append(m)
    mesh.polygons.foreach_set("material_index", slot)
    mesh.update()


parts = [ob]
for k in range(1, count):
    new = ob.copy()
    new.data = me.copy()
    new.name = new.data.name = f"{NAME}_{k + 1}"
    for c in ob.users_collection:
        c.objects.link(new)
    cut(new.data, k)
    parts.append(new)
cut(me, 0)
faces = [len(o.data.polygons) for o in parts]
if sum(faces) != total or max(faces) > LIMIT:
    raise SystemExit(f"FUH4 pieces do not add up: {faces}, {total} faces before")
print(f"FUH4 University Hall: own glass, {total} faces in {count} pieces {faces},",
      sum(len(o.data.materials) for o in parts), "drawn parts")
