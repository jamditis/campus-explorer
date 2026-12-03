# ws309 f309e (merge208 CHAIN, on ws309d): Codex P1 on #366 — the floor's name (67 chars) was cut to 63 by Blender and lost its
# UNVERIFIED marker. Rename to a shorter name that keeps it. Rename only.
import bpy
TAG='F309E'; OLD='WS309_Kasser_ADA_ramp_EW_run1_landing_floor_PH01_LIDAR_UNVERIFI'; NEW='WS309_Kasser_ADA_ramp_EW_floor_landing_PH01_LIDAR_UNVERIFIED'
o=bpy.data.objects[OLD]; o.name=NEW; o.data.name=NEW; assert o.name==NEW
print(TAG,'renamed',o.name,len(o.name),[x.name for x in bpy.data.objects if x.name.startswith('WS309') and 'UNVERIFIED' not in x.name])
