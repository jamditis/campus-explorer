import bpy, os, re
from mathutils import Vector

FILE = "/workspace/nj-scenes/montclair-state/montclair_state.blend"
bpy.ops.wm.open_mainfile(filepath=FILE)
sc = bpy.context.scene
if "WP2_World_GOLDEN" in bpy.data.worlds:
    sc.world = bpy.data.worlds["WP2_World_GOLDEN"]
for o in sc.objects:
    if o.type == "LIGHT":
        o.hide_render = not o.name.endswith("GOLDEN")

# Inspect Dickson Hall roof & nearby objects
for o in sc.objects:
    if "dickson" in o.name.lower() and o.type == "MESH":
        me = o.data
        xs = [v.co.x for v in me.vertices]
        ys = [v.co.y for v in me.vertices]
        zs = [v.co.z for v in me.vertices]
        slots = {}
        for p in me.polygons:
            slots[p.material_index] = slots.get(p.material_index, 0) + 1
        mats = [m.name if m else "None" for m in me.materials]
        print(f"DICKSON_OBJ {o.name} | polys={len(me.polygons)} | x=[{min(xs):.2f},{max(xs):.2f}] y=[{min(ys):.2f},{max(ys):.2f}] z=[{min(zs):.2f},{max(zs):.2f}] | slots={slots} | mats={mats[:4]}", flush=True)

TRX = re.compile(r"band_to_DTM|terrain|_cut|clamp|LiDAR_patch|regrid|seam_ramp|edge_grade|hump", re.I)
for o in sc.objects:
    if o.type in ("CAMERA", "LIGHT"): continue
    for m in o.modifiers:
        if m.type == "NODES" and TRX.search(m.name) and "skirt" not in m.name.lower():
            continue
        m.show_viewport = False; m.show_render = False

orig_hide = {o.name: o.hide_render for o in sc.objects if o.type not in ("CAMERA", "LIGHT")}
cam_data = bpy.data.cameras.new("DiagCam")
cam = bpy.data.objects.new("DiagCam", cam_data)
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.clip_start = 0.1; cam.data.clip_end = 3000

sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
sc.cycles.samples = 8; sc.cycles.use_denoising = True
sc.render.resolution_x = 1280; sc.render.resolution_y = 720
sc.render.resolution_percentage = 50
sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 85
sc.render.threads_mode = "FIXED"; sc.render.threads = 4
sc.render.use_simplify = True; sc.cycles.texture_limit_render = "1024"

shots = [
    ("dickson_SW", (-240, -70, 20, 220), (-218, 52, 198, -156, 118, 149, 34)),
    ("dickson_NE", (-240, -70, 20, 220), (-95, 182, 198, -156, 118, 149, 34)),
    ("freeman", (-165, -20, -280, -110), (-145, -255, 195, -91, -196, 146, 34)),
    ("sprague", (-170, 15, -70, 130), (-130, -55, 200, -77, 30, 146, 32)),
]

os.makedirs("/workspace/nj-scenes/montclair-state/renders/test", exist_ok=True)
for tag, (cx0, cx1, cy0, cy1), (cx, cy, cz, tx, ty, tz, fl) in shots:
    for o in sc.objects:
        if o.type in ("CAMERA", "LIGHT"): continue
        if orig_hide[o.name] or o.name.startswith(("Context_skirt", "BD_farfield")):
            o.hide_render = True; continue
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        xs = [v.x for v in bb]; ys = [v.y for v in bb]
        o.hide_render = (max(xs) < cx0 or min(xs) > cx1 or max(ys) < cy0 or min(ys) > cy1)
    cam.location = (cx, cy, cz)
    cam.data.lens = fl
    cam.rotation_euler = (Vector((tx, ty, tz)) - Vector((cx, cy, cz))).to_track_quat("-Z", "Y").to_euler()
    fp = f"/workspace/nj-scenes/montclair-state/renders/test/20261218_ws420_diag_{tag}.jpg"
    sc.render.filepath = fp
    bpy.ops.render.render(write_still=True)
    print("WROTE", fp, flush=True)
