# CHAIN: Memorial Auditorium and the Speech Building (Fox Studio Theatre) in tan brick.
# Joe's photo 20261201_112358 (Fox Studio Theatre and the stage block across the lawn) shows both as flat-roofed tan
# brick and block masses with almost no windows; the model had them in white mission stucco with shader-only windows
# (which the web export drops). This swaps the stucco on their walls, skirts and roof edges for the cream brick the
# Freeman walls already use, and turns the shader windows off so Blender and the viewer agree.
import bpy

TAG = "FCM_MEMSPEECH"
NEW = "WS154_Freeman_cream_brick_endwall_plane_UNVERIFIED"
OLD = "Wall_stucco_mission"
OBJS = [
    "Memorial Auditorium walls",
    "OO_skirt_Memorial Auditorium walls",
    "Memorial Auditorium roof (LiDAR levels, blocks UNVERIFIED)",
    "Speech Building walls (ws412 NW eave height UNVERIFIED)",
    "OO_skirt_Speech Building walls",
    "OV_gapfill_Speech Building walls",
    "OR_skirt_win_Speech Building walls",
    "Speech Building roof (LiDAR, ws410 step lines UNVERIFIED)",
]
miss = [n for n in OBJS if n not in bpy.data.objects] + [n for n in (NEW, OLD) if n not in bpy.data.materials]
if miss:
    raise SystemExit(TAG + " missing " + repr(miss))
new = bpy.data.materials[NEW]; old = bpy.data.materials[OLD]
swapped = 0
for n in OBJS:
    ob = bpy.data.objects[n]
    if ob.data.users > 1:
        raise SystemExit(TAG + " shared mesh on " + n)
    for s in ob.material_slots:
        if s.material == old:
            s.material = new
            swapped += 1
    if "win_top" in ob.keys():
        ob["win_top"] = 0.0
print(TAG, "slots swapped", swapped, "objects", len(OBJS), "material", NEW, "stucco users left", old.users)
