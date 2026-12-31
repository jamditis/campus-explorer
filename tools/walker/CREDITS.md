# Where the walkers come from

`models/walkers/*.glb` are made by `build.py` from the files below, all fetched on 30 December 2026 and all under
[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) (the licence is on each source page; the library's zip has it as
`License.txt` too). The files themselves are not in the repository. `build.py` looks for them by the names in the first column.

| File | Used for | Source page | Author | sha256 |
|---|---|---|---|---|
| `library.glb` | The clips of `hawk`, `hoodie` and `tee`: walk, jog, sprint, stand, in the air, landing | [Universal Animation Library](https://opengameart.org/content/universal-animation-library), standard version, `Godot/AnimationLibrary_Godot_Standard.glb` | Quaternius | `1b7bf67866360665426bb99e4c71bd619f19b408453c24e30f0c3071601eee5c` |
| `hoodie.glb` | The body of `hoodie`, in our colours | [Hoodie Character](https://poly.pizza/m/gKLBoRsyKe) | Quaternius | `0de1bcd789d409214cf82f66f61daeb53d2f7de6d914b23e7b3660bfb3dee61e` |
| `woman.glb` | The body of `tee`, in our colours | [Animated Woman](https://poly.pizza/m/qJ2gsTUBHL) | Quaternius | `a2212729826b718e59e698211ed3951c22459b48733b1ee6a24fac0abf74dca8` |
| `adventurer.glb` | The backpack of both, in our colours | [Adventurer](https://poly.pizza/m/5EGWBMpuXq) | Quaternius | `4a8639cd8eee9d8a150464edc25eb0536ced464790704a64e40c8620d99f66db` |

The red hawk's body (`hawk.py`) is our own design, modelled in code after the red-tailed hawk, the bird. No picture, logo or
costume of a mascot was used or looked at.

Screech (`screech.py`), body, movements and call (`tools/sound/screech.py`), is our own design, made in code from a brief in words;
no model, picture or recording is in it.
