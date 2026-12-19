# CHAIN: Calcia Hall's walls in one even brick. Calcia wore two versions of the same brick: PE_Calcia_brick_slot_windows
# (with shader-painted windows, which the web export averages into a dark grey-brown, 0.22, 0.18, 0.17) on most faces
# and QB_Calcia_brick_no_shader_windows (0.38, 0.29, 0.24) on the rest, so the viewer drew the walls in two tones.
# Calcia's slot windows are modelled (PS_Calcia_slot_reveals_glass, PT_Calcia_slot_glazing), so the brick without
# shader windows takes the place of the other on every Calcia object. No geometry changes.
import bpy

TAG = "FCM_CALCIA_BRICK"
OLD = "PE_Calcia_brick_slot_windows_UNVERIFIED"
NEW = "QB_Calcia_brick_no_shader_windows_UNVERIFIED"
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
    if "Calcia" not in ob.name:
        others.append(ob.name)
        continue
    if ob.data.users > 1:
        raise SystemExit(TAG + " shared mesh on " + ob.name)
    for s in hit:
        s.material = new
    swapped.append(ob.name)
print(TAG, "objects swapped", len(swapped), "slots on non-Calcia objects left alone", len(others), others[:5])
print(TAG, "old material users now", old.users)
