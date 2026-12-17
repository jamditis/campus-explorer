# ws410 f410a (CHAIN for run410.sh): Codex P1 on PR #471. ws409 flattened Finley Hall's roof to one inferred level (no roof photo),
# but left the object named 'Finley Hall roof (LiDAR)' and its note without an UNVERIFIED marker. Rename the object (and its mesh)
# to mark it UNVERIFIED and add the marker to the note. No geometry change. Tile plan updated separately (chunks.json).
import bpy
o=bpy.data.objects['Finley Hall roof (LiDAR)']
new='Finley Hall roof (LiDAR, ws409 level UNVERIFIED)'
assert new not in bpy.data.objects
o.name=new
if o.data.users==1: o.data.name=new
o['mx_note_ws409']='ws409: two-level LiDAR drape with a diagonal staircase flattened to one roof at the lower level (inferred, no roof photo; UNVERIFIED)'
o['mx_note_ws410']='ws410: renamed to mark the ws409 inferred roof level UNVERIFIED (Codex P1 on PR #471)'
print('F410A renamed to',o.name,'mesh',o.data.name,flush=True)
