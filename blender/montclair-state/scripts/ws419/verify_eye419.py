import bpy, bmesh, os, re
from mathutils import Vector

FILE = "/workspace/nj-scenes/montclair-state/montclair_state_ws419a.blend"
bpy.ops.wm.open_mainfile(filepath=FILE)

# Verify slot-0 mesh integrity
obj = bpy.data.objects["Susan A. Cole Hall roof (LiDAR)"]
bm = bmesh.new()
bm.from_mesh(obj.data)
m0_faces = [f for f in bm.faces if f.material_index == 0]
neg_nz = sum(1 for f in m0_faces if f.normal.z <= 0)
non_man = 0
bnd = 0
for e in bm.edges:
    f0 = [f for f in e.link_faces if f.material_index == 0]
    if len(f0) == 1: bnd += 1
    elif len(f0) > 2: non_man += 1
print(f"VERIFY419 m0_faces={len(m0_faces)} neg_nz={neg_nz} bnd_edges={bnd} non_manifold={non_man}", flush=True)
bm.free()

# Render unobstructed eye_SW and eye_NE views
sc = bpy.context.scene
if "WP2_World_GOLDEN" in bpy.data.worlds:
    sc.world = bpy.data.worlds["WP2_World_GOLDEN"]
for o in sc.objects:
    if o.type == "LIGHT":
        o.hide_render = not o.name.endswith("GOLDEN")

TRX = re.compile(r"band_to_DTM|terrain|_cut|clamp|LiDAR_patch|regrid|seam_ramp|edge_grade|hump", re.I)
cx0, cx1, cy0, cy1 = -215.0, -15.0, -180.0, -15.0
for o in sc.objects:
    if o.type in ("CAMERA", "LIGHT"): continue
    if o.hide_render or o.name.startswith(("Context_skirt", "BD_farfield")):
        o.hide_render = True; continue
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    xs = [v.x for v in bb]; ys = [v.y for v in bb]
    if max(xs) < cx0 or min(xs) > cx1 or max(ys) < cy0 or min(ys) > cy1:
        o.hide_render = True; continue
    for m in o.modifiers:
        if m.type == "NODES" and TRX.search(m.name) and "skirt" not in m.name.lower():
            continue
        m.show_viewport = False; m.show_render = False

cam_data = bpy.data.cameras.new("C419e")
cam = bpy.data.objects.new("C419e", cam_data)
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.clip_start = 0.1; cam.data.clip_end = 3000

sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
sc.cycles.samples = 16; sc.cycles.use_denoising = True
sc.render.resolution_x = 1280; sc.render.resolution_y = 720
sc.render.resolution_percentage = 70
sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 88
sc.render.threads_mode = "FIXED"; sc.render.threads = 4
sc.render.use_simplify = True; sc.cycles.texture_limit_render = "1024"

shots = [
    ("eye_SW", (-138, -148, 134, -112, -104, 145, 32)),
    ("eye_NE", ( -72,  -44, 137, -108,  -90, 145, 32)),
]
for name, (cx, cy, cz, tx, ty, tz, fl) in shots:
    cam.location = (cx, cy, cz)
    cam.data.lens = fl
    cam.rotation_euler = (Vector((tx, ty, tz)) - Vector((cx, cy, cz))).to_track_quat("-Z", "Y").to_euler()
    fp = f"/workspace/nj-scenes/montclair-state/renders/wip/20261218_0644_ws419a_cole_{name}.jpg"
    sc.render.filepath = fp
    bpy.ops.render.render(write_still=True)
    print("WROTE", fp, flush=True)
