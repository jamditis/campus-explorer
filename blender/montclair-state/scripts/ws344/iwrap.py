# ws343 read-only inspector: modifiers off at load_post (like merge208), run CHAIN scripts, exit without saving.
import bpy, os, sys
from bpy.app.handlers import persistent
@persistent
def _off(*a):
    for o in bpy.data.objects:
        for m in o.modifiers: m.show_viewport=False
bpy.app.handlers.load_post.append(_off)
bpy.ops.wm.open_mainfile(filepath=os.environ.get('INF','/workspace/nj-scenes/montclair-state/montclair_state.blend'))
S='/workspace/nj-scenes/montclair-state/scripts/'
for f in os.environ['CHAIN'].split(): exec(open(S+f).read())
sys.stdout.flush(); os._exit(0)
