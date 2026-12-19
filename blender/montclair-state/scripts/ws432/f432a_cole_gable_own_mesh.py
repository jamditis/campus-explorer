# sbx-cesouth S03b (merge208 CHAIN, after S03): the two arched windows S03 copied onto Cole Hall's north addition gable
# shared the original window's mesh data, so the export could write them as instances of one mesh. In ws427 a thin half
# outline floated beside two of the arches. In Blender all three sit flush (surround 0 to 0.16 m proud of the wall, glass
# at 0.05 m), so each copy now gets its own mesh, like the original: three plain meshes, the same faces as before.
import bpy
TAG = 'FSOUTH03B'
WIN = 'WS6_Cole_gable_arched_window_UNVERIFIED'
COPIES = ('S03_Cole_addition_gable_arched_window_W_UNVERIFIED', 'S03_Cole_addition_gable_arched_window_E_UNVERIFIED')
win = bpy.data.objects.get(WIN)
if win is None: raise SystemExit(TAG + ' missing ' + WIN)
done = 0
for nm in COPIES:
    o = bpy.data.objects.get(nm)
    if o is None: raise SystemExit(TAG + ' missing ' + nm)
    if o.data.users > 1:
        o.data = o.data.copy(); o.data.name = nm; done += 1
print(TAG, 'copies given their own mesh', done, flush=True)
