import bpy, os, re
from mathutils import Vector

FILE = os.environ["FILE"]
TAG = os.environ.get("TAG", "ws420a")
OUTDIR = os.environ.get("OUTDIR", "/workspace/nj-scenes/montclair-state/renders/test")
SAMPLES = int(os.environ.get("SAMPLES", "16"))
RES_PCT = int(os.environ.get("RES_PCT", "75"))

bpy.ops.wm.open_mainfile(filepath=FILE)
sc = bpy.context.scene
if "WP2_World_GOLDEN" in bpy.data.worlds:
    sc.world = bpy.data.worlds["WP2_World_GOLDEN"]
for o in sc.objects:
    if o.type == "LIGHT":
        o.hide_render = not o.name.endswith("GOLDEN")

TRX = re.compile(r"band_to_DTM|terrain|_cut|clamp|LiDAR_patch|regrid|seam_ramp|edge_grade|hump", re.I)
for o in sc.objects:
    if o.type in ("CAMERA", "LIGHT"): continue
    for m in o.modifiers:
        if m.type == "NODES" and TRX.search(m.name) and "skirt" not in m.name.lower():
            continue
        m.show_viewport = False; m.show_render = False

orig_hide = {o.name: o.hide_render for o in sc.objects if o.type not in ("CAMERA", "LIGHT")}
cam_data = bpy.data.cameras.new("WipCam420")
cam = bpy.data.objects.new("WipCam420", cam_data)
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.clip_start = 0.1; cam.data.clip_end = 3000

sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.render.resolution_x = 1280; sc.render.resolution_y = 720
sc.render.resolution_percentage = RES_PCT
sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 88
sc.render.threads_mode = "FIXED"; sc.render.threads = 4
sc.render.use_simplify = True; sc.cycles.texture_limit_render = "1024"

shots = [
    ("dickson_calcia_aerial_SW", (-240, -55, 20, 245), (-212, 48, 198, -135, 132, 146, 32)),
    ("dickson_eye_SE", (-205, -105, 55, 175), (-148, 70, 140.5, -137, 99, 142.0, 32)),
    ("dickson_closeup_SE", (-205, -105, 55, 175), (-148, 72, 152, -136, 101, 141.5, 36)),
    ("calcia_eye_SW", (-145, -55, 115, 245), (-132, 145, 154, -95, 178, 144, 34)),
]

os.makedirs(OUTDIR, exist_ok=True)
for name, (cx0, cx1, cy0, cy1), (cx, cy, cz, tx, ty, tz, fl) in shots:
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
    fp = os.path.join(OUTDIR, f"{TAG}_{name}.jpg")
    sc.render.filepath = fp
    bpy.ops.render.render(write_still=True)
    print("WROTE", fp, flush=True)
