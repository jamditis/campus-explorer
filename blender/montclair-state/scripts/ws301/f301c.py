# ws301 f301c: f301a/f301b appended the ws296 terrain mesh to copy its vertex coords; its materials pulled in 8 duplicate packed images
# (.001/.002/.003 copies, ~10 MB) that were saved with ws301b although nothing uses them. Remove those (only if 0 users) and save ws301c.
import bpy
N=['Grass004_1K-JPG_Color.jpg.002','Grass004_1K-JPG_Color.jpg.003','Grass004_1K-JPG_NormalGL.jpg.002','Grass004_1K-JPG_NormalGL.jpg.003','Grass004_1K-JPG_Roughness.jpg.001','ScatteredLeaves008_1K-JPG_Color.jpg.001','WM_litter_mask.001','ws75_grandstand_roof_lawn_mask.png.001']
for n in N:
    im=bpy.data.images.get(n)
    print('F301C',n,'users',im.users if im else None, 'fake',im.use_fake_user if im else None)
    if im and im.users-(1 if im.use_fake_user else 0)==0: bpy.data.images.remove(im); print('F301C removed',n)
for m in bpy.data.materials:
    if m.users==0: print('F301C orphan material',m.name)
bpy.ops.wm.save_as_mainfile(filepath='/workspace/nj-scenes/montclair-state/montclair_state_ws301c.blend',compress=True,copy=True); print('F301C SAVED')
