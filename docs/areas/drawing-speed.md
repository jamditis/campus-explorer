# Drawing speed and shaders

## The first step of a walk

- **Bounds:** `box` in the manifest holds the bounds of a detail file's meshes in metres, without the meshes drawn as copies (`manifest.py`).
- **First batch:** a walk waits for the walker's own square and for the files whose meshes come within 45 m of the walker (`underfoot` and `UNDERFOOT` in `viewer/schedule.js`). `isLoaded` and `prioritize` use the same rule. The detail levels draw the other files until they come.
- **After the first step:** the full tiles round the walker come beside the levels of the view (`runOff`), because a walker who runs off at once is at the next square before those levels are in.
- **Order:** the files that lie within 45 m of the way to the place ahead come first, in the order in which the walker gets there (`loadOrder` in `viewer/near-math.js`).
- **Ground not in yet:** the walker stops at the edge until it comes. The detail levels carry nobody.

## Shaders before the first draw

- **Rule:** three.js builds a shader at the first draw unless the page asks for it earlier, and the page stands still for it. So what joins the scene goes through `app.look.arrive(meshes)`: it builds the shaders and those of the shadows in the background, and the meshes draw when they are ready (`drawOnce` in `viewer/compile.js`).
- **Who uses it:** the floor, the track beyond the station, the stars, the character and the cards of the trees. Tiles build theirs before they join (`toChip` in `viewer/world.js`).
- **Not for squares of the other town:** they share materials with what is in view, and `arrive` hides a material until it can draw.
- **Cover:** it also waits for the shaders of the tree cards (`cardsSettled` in `trees.js`).
- **Upload:** the small shader of `viewer/upload.js` is built as the page starts, before the tiles ask for theirs.
- **Water and snow on the ground:** they are half of the work of building a surface's shader with Direct3D. So the shaders of a dry day leave them out (`WX_GROUND` in `viewer/weather-glsl.js`). The first rain or snow of a visit builds the others in the background (`viewer/wet-ground.js`), and the ground turns wet or white over 3 s once they are ready. A light probe without light in the scene tells three.js which ones to use. A visit that begins in rain or snow has them from the start, and so does a still (`?capture`).
- **From the head of a file:** a tile's file begins with the list of its meshes and materials. As soon as that part is in, the page makes empty meshes with the same materials and layouts from it and asks for their shaders (`askEarly` in `viewer/world.js`, `viewer/early-math.js`, `dressAhead` in `look.js`), while the shapes are still on their way. Each picture is one dot in them, except the sheet of letters, which its plugin reads itself (`keeps`). They never join the scene and are freed when the tile is in. What dresses a tile (`decorate`, `applyLandcover`) must do the same in `dressAhead`, or the shader that was asked for early is not the one that is used.
- **Bloomfield:** behind the film its shaders are asked for a few at a time, so that the film goes on. Under the loading cover, where no picture is there to hold, they all go to the browser at once (`hidden` of `compileGently`).
- **First draw:** a built shader is not all that a graphics card needs. The driver puts it together with the layout of a shape at their first draw, and the picture waits for that. So each kind of thing is drawn once into one pixel under the loading cover, beside the downloads (`viewer/first-draw.js`). The cover lifts after a last pass. The pages of shapes (`viewer/parts.js`) take part wherever the camera looks, with one corner each. What comes later, or stands behind the walker, is drawn ahead in the same way, one kind at a time, whenever the walker has stood still for 0.7 s. Plants and things that their own module hides by distance take part too, when their shader is ready.
- **The first picture has the graphics card for itself:** squares and levels that come between the walker's own squares and the second picture wait with their shaders, 3 s at most (`firstPicture` in `viewer/world.js`). A square that somebody waits for by name does not wait. The floor's shader is asked for at `scene:start`. In first person the walker's figure is loaded 1.5 s after the first picture (`wearLater` in `app.js`).
