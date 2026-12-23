# Texture credits

All tileable textures here are from [ambientCG](https://ambientcg.com/), licensed CC0, resized to 512 px and brightness-normalised (the pavers and the brick are drawn in code, `viewer/pavers-math.js`, and so are the clay roof tiles, `viewer/roof-math.js`) so the model's own base colours tint them: Asphalt026B, Concrete034, Grass004, Ground054, Plaster001, Gravel022, WoodChips002, Granite002A, Metal032, Wood049, Bark007. The alpha channel holds each set's displacement map (or colour luminance where there is none), used for shading relief. The colour files are WebP at quality 80, their height channel (alpha) at 60.

Normal maps (`*_n.webp`, 512 px) are the same ambientCG sets' NormalGL maps, CC0, for every category except stone and metal (their normal maps are flat).
