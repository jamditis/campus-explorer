# ws398 f398e (Codex P1 on PR 455): the rebuilt Memorial Auditorium roof keeps the scan's three heights, but its block outlines are
# inferred (straightened from the raster, massing read from the 1970 slide), so the object name says so (AGENTS.md rule 2).
import bpy
OLD='Memorial Auditorium roof (LiDAR)'; NEW='Memorial Auditorium roof (LiDAR levels, blocks UNVERIFIED)'
o=bpy.data.objects[OLD]; assert NEW not in bpy.data.objects
o.name=NEW; assert o.name==NEW,o.name
if o.data.users==1: o.data.name=NEW
print('F398E renamed',OLD,'->',o.name,flush=True)
