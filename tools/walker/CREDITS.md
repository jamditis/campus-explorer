# Where the walkers come from

`models/walkers/*.glb` are made by `build.py`. One file comes from elsewhere, fetched on 30 December 2026 under
[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) (the licence is on its page and in its zip as `License.txt`). It is
not in the repository; `build.py` looks for it by the name in the first column.

| File | Used for | Source page | Author | sha256 |
|---|---|---|---|---|
| `library.glb` | The clips of `hawk` and `hawkette`: walk, jog, sprint, stand, in the air, landing | [Universal Animation Library](https://opengameart.org/content/universal-animation-library), standard version, `Godot/AnimationLibrary_Godot_Standard.glb` | Quaternius | `1b7bf67866360665426bb99e4c71bd619f19b408453c24e30f0c3071601eee5c` |

Hawk's body (`hawk.py`) is our own design, modelled in code after the red-tailed hawk, the bird. No picture, logo or
costume of a mascot was used or looked at.

Hawkette's body (`hawkette.py`) is our own design too, after what
[Wikipedia's article on the red-tailed hawk](https://en.wikipedia.org/wiki/Red-tailed_hawk) says of the pale Krider's hawk and
of young birds: paler, most of all on the head, yellowish eyes, a pale brown tail with about six darker bars. The white on
her back, the ruff and the dark front edge of the open wing are UNVERIFIED. Nothing on her is taken from a mascot.

Screech (`screech.py`), body, movements and call (`tools/sound/screech.py`), is our own design, made in code from a brief in words;
no model, picture or recording is in it.
