# ws331 f331b (on ws331a): the Stone Hall 1 m tree line continues: Trees_assets_LiDAR trunks at x=153.5 every 1 m from y 200.5.
# 2020 ortho: north of y~226 that column is on the paved strip/road beside Stone Hall's east wall -> delete y>=226.5 (5 trees,
# crowns 5-8 m reaching the wall). South of that it is the wood edge (real trees, but a 1 m picket is a LiDAR-grid artefact):
# thin to one trunk every 4 m (keep y 200.5, 204.5, 208.5, 212.5, 216.5, 220.5). Thinning spacing UNVERIFIED.
import bpy
TAG='F331B'; OB=bpy.data.objects; KEEPY={200.5,204.5,208.5,212.5,216.5,220.5}; n=0
for o in list(OB):
    if o.type!='MESH' or 'Trees_assets_LiDAR' not in [c.name for c in o.users_collection]: continue
    t=o.matrix_world.translation
    if abs(t.x-153.5)<0.05 and 200<t.y<240 and round(t.y,1) not in KEEPY:
        _OFF[:]=[(on,mn) for on,mn in _OFF if on!=o.name]; print(TAG,'deleted',o.name,'%.1f'%t.y,flush=True); OB.remove(o,do_unlink=True); n+=1
print(TAG,'deleted total',n,flush=True)
