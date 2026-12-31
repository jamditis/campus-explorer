# Water and flags

## Water

`viewer/water.js` draws every water surface: the campus's ponds and pools, and the two lakes of the town (`lakes.glb`, see "The town's lakes").
Its waves are one square of 256 x 256 points, made in code from a spectrum of wind waves (`water-math.js` `wavePicture`), so nothing is
downloaded. A worker makes it (`aside.js`); until then the water is level.

- **Motion.** Four copies of the square, 3 to 61 m wide, run over each other with the wind of the weather, each at the speed its main
  waves have in deep water. A larger, slower pattern makes the streaks where gusts touch the water. The steepness follows the wind
  (`slopeIn`: Cox and Munk's measure for the sea, with a quarter of its growth; UNVERIFIED for a lake). In rain, rings run out where drops fall.
- **Mirror.** Water mirrors the sky, and the woods of its shore, which it reads from the map of the woods (`canopyMap`) at four distances
  along the mirrored ray. It mirrors no buildings. What a pixel is too wide to show of the waves becomes roughness, so the sun's path on the water
  is as wide as the waves are steep. Seen low, water shows mostly the slopes that lean to the eye, so it mirrors the sky higher up.
- **A still view.** `rate` asks for 24 pictures a second (15 on lite) while water is in the view, a metre of it is 2 pixels or wider and no
  building hides it. It stops as the flags do: 2 minutes after the last input, 45 s on lite, and none with reduced motion or a low battery.

## Flags

The campus's flags (before Susan A. Cole Hall, at the field by Yogi Berra Drive, on Route 46) fly in the wind of the weather. The build lays each as a still shape (`blender/scripted/furniture.py`
`flag_cloth`), one mesh for each colour. `viewer/flags.js` `dress` takes the flags of a tile when it comes (`look.js` `decorate`) and makes one mesh of them: every point knows how far along and
down its flag it lies (`flags-math.js` `readFlags`), and the vertex shader lays it for the wind of the moment. A shape that is more than 4 mm off the build's own formula stays as it is, so a
change of `flag_cloth` changes `BUILT` too (`tests/flags.test.mjs` compares the two).

- **How it hangs** (`hang`): the cloth leans where its weight and the push of the air are in balance: about 45 degrees under level at 3.5 m/s, nearly level in a storm. Under 3 m/s it gathers (`folds`): limp in still air, in folds beside its pole. Waves
  run along it, one for each two lengths of air that go by, so a stronger wind makes it beat faster. The cloth's weight, its drag and the folds are UNVERIFIED.
- **The wind** (`weather.js` `wind`): `blow` and `puff` of the weather, the mean and its gusts in m/s, from the bearing 290. Under the actual weather they are the airport's own
  numbers, with its bearing; when the wind shifts, the report names none, and 290 holds. The clouds, the rain and the snow go the same way. `windAt` makes the gusts, in beats that are UNVERIFIED.
- **Pictures:** a still view draws for a flag only when it can be seen to move: 24 a second (15 on the lite profile) for one of 24 pixels or more, 8 from 8 pixels on, none for a smaller one, one out of view or behind
  a wall (`rate`, `app.js` `swayFps`). It stops as the trees' sway does, on the lite profile after 45 s. A device that takes more than 80 ms for a picture, and a tool that takes stills (`?capture`), get none of these pictures: the flags stand there until the view moves. With `prefers-reduced-motion` the flags stand still in the mean wind.
- **Shadow:** in the pose of the mean wind (the shadow map is drawn only when something changes); a new wind asks for a new map. The detail levels far off keep the build's still shape.
