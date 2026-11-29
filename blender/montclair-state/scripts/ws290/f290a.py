# ws290 f290a (merge208 CHAIN): Life Hall's new hip over the low wing takes the material of Life Hall's own roof. ws281 gave it
# 'Roof_barrel_tile_course' (the eave course's), which the viewer draws grey-blue next to the rest of the roof
# ('Roof_tile_or_membrane'); f281a.py now uses the roof's own material, and this applies it to the main file.
import bpy
TAG = 'F290A'
o = bpy.data.objects['WS281_LifeHall_hip_step_walls_cornice_UNVERIFIED']
slots = [i for i, s in enumerate(o.material_slots) if s.material and s.material.name == 'Roof_barrel_tile_course']
if len(slots) != 1: raise SystemExit(TAG + ' refused: expected one Roof_barrel_tile_course slot, found %d' % len(slots))
o.data.materials[slots[0]] = bpy.data.materials['Roof_tile_or_membrane']
print(TAG, o.name, 'slot', slots[0], '-> Roof_tile_or_membrane', flush=True)
