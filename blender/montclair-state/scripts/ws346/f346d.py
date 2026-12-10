# ws346 f346d: the f346a dry plant material took its colour from the wrong ramp (base colour runs Color Ramp -> F342C
# hue/sat -> mix; F340B_ramp only feeds nothing visible), so the 12 'dry' plants still rendered green. Set the base 'Color
# Ramp' of WS346_Court_low_plants_dry_straw_UNVERIFIED to a dull dry brown (dark, so it reads as dead foliage, not stones) and keep the F342C hue nodes neutral. UNVERIFIED.
import bpy
TAG='F346D'; m=bpy.data.materials['WS346_Court_low_plants_dry_straw_UNVERIFIED']; nt=m.node_tree
E=nt.nodes['Color Ramp'].color_ramp.elements; E[0].color=(0.055,0.042,0.02,1); E[-1].color=(0.15,0.11,0.05,1)
for n in ('F342C_dark','F342C_light'): nt.nodes[n].inputs['Hue'].default_value=0.5
nt.nodes['F342C_light'].inputs['Value'].default_value=1.1  # first try (ramp 0.11-0.33, value 1.45) read as pale stones
print(TAG,'ramp',[tuple(round(c,3) for c in e.color) for e in E],flush=True)
