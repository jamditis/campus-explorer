# ws279 dry run: open the main file as merge208 does (every modifier off at load), run the CHAIN, do not save.
import bpy, os
from bpy.app.handlers import persistent
@persistent
def _off(*a):
    for o in bpy.data.objects:
        for m in o.modifiers: m.show_viewport = False
bpy.app.handlers.load_post.append(_off)
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
for f in os.environ['CHAIN'].split():
    exec(open(f).read())
print('DRY279 done', flush=True)
