# CHAIN: Dickson Hall's brick reads warm orange-tan, as in the Montclarion main-entrance photo and the Commons view.
# Most of Dickson wore PE_Dickson_brick_buff_no_red_spandrel_UNVERIFIED, which mixes shader-painted windows into the
# brick. The web export averages that dark window colour into the base colour, so the viewer drew Dickson dark brown
# (exported linear 0.27, 0.20, 0.16). Dickson's windows are modelled (PV2 reveals, PU frames), so the same brick
# without shader windows (QB_Dickson_brick_no_shader_windows_UNVERIFIED, exported 0.49, 0.33, 0.22) takes its place
# on every Dickson object. No geometry changes; one material fewer in the tiles that held both.
import bpy

TAG = "FCM_DICKSON_BRICK"
OLD = "PE_Dickson_brick_buff_no_red_spandrel_UNVERIFIED"
NEW = "QB_Dickson_brick_no_shader_windows_UNVERIFIED"
miss = [n for n in (OLD, NEW) if n not in bpy.data.materials]
if miss:
    raise SystemExit(TAG + " missing " + repr(miss))
old = bpy.data.materials[OLD]; new = bpy.data.materials[NEW]
swapped, others = [], []
for ob in bpy.data.objects:
    if ob.type != "MESH":
        continue
    hit = [s for s in ob.material_slots if s.material == old]
    if not hit:
        continue
    if "Dickson" not in ob.name:
        others.append(ob.name)
        continue
    if ob.data.users > 1:
        raise SystemExit(TAG + " shared mesh on " + ob.name)
    for s in hit:
        s.material = new
    swapped.append(ob.name)
print(TAG, "objects swapped", len(swapped), "slots on non-Dickson objects left alone", len(others), others[:5])
print(TAG, "old material users now", old.users)
