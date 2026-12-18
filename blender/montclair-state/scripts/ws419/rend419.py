import bpy, os, re
from mathutils import Vector

FILE = os.environ["FILE"]
TAG  = os.environ["TAG"]
TS   = os.environ["TS"]
OUTDIR = "/workspace/nj-scenes/montclair-state/renders/wip"
os.makedirs(OUTDIR, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=FILE)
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

cam_data = bpy.data.cameras.new("C419")
cam = bpy.data.objects.new("C419", cam_data)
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
    ("aerial_S",      (-115, -185, 198, -114,  -95, 146, 32)),
    ("eye_SW",        (-138, -148, 134, -112, -104, 145, 32)),
    ("eye_NE",        ( -72,  -44, 137, -108,  -90, 145, 32)),
    ("closeup_E_hip", ( -72, -148, 164,  -85, -108, 146, 48)),
]

for name, (cx, cy, cz, tx, ty, tz, fl) in shots:
    cam.location = (cx, cy, cz)
    cam.data.lens = fl
    cam.rotation_euler = (Vector((tx, ty, tz)) - Vector((cx, cy, cz))).to_track_quat("-Z", "Y").to_euler()
    fp = f"{OUTDIR}/{TS}_{TAG}_cole_{name}.jpg"
    sc.render.filepath = fp
    bpy.ops.render.render(write_still=True)
    print("WROTE", fp, flush=True)

for l in open("/proc/self/status"):
    if l.startswith("VmHWM"):
        print("MEM419", l.strip(), flush=True)
