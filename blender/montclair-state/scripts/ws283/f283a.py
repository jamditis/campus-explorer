# ws283 f283a (merge208 CHAIN): the Quad Road lawn grass points cite their evidence, not a rule nobody gave. Their UNVERIFIED
# property said the Webster Hall site was kept as lawn per Joe on Nov 4; Joe gave no such rule (coordinator, Nov 29) and the
# site is the Interdisciplinary Science Building's construction site (blender/scripted/webster). The points themselves stay:
# they lie on the lawn north of Quad Road and none on Webster Hall's footprint (tj_main.py placed them only on ground hits).
import bpy
TAG = 'F283A'
o = bpy.data.objects['TJ_Webster_lawn_grass_points_UNVERIFIED']
old = o.get('UNVERIFIED')
o['UNVERIFIED'] = 'lawn north of Quad Road from the 2020 ortho and LiDAR ground hits; clump density copied from QV'
print(TAG, o.name, 'UNVERIFIED', repr(old), '->', repr(o['UNVERIFIED']), flush=True)
