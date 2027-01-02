# Loading, files and offline

How the files of the viewer and of the two places come to a device, what the page does when one does not come, and what it keeps. It describes the viewer as it is now. `docs/STATE-MACHINES.md` has the flows that were written down before this file: "Startup", "Downloads and retries", "Offline cache" and "Bloomfield". Each section here adds to the one that it names.

## When the offline store begins

Adds to "Offline cache" in `docs/STATE-MACHINES.md`. On a phone the worker is registered when the campus is complete (`scene:complete`), or when all squares of Bloomfield are in (`town:complete`), whichever comes first. A visit that begins in Bloomfield has no complete campus before the way back.

## A square of Bloomfield that is out

Adds to "Bloomfield" in `docs/STATE-MACHINES.md`.

`viewer/loan.js`, on the light profile only. A phone has the points of a shape twice, on the chip and in the page, where rays, walls and heights read them. A square that is out is drawn as before, and its points are not in the page: its lists of corners stay, its solids and their trees are gone, and no ray meets it (`world.lendGuest`). To come back its file is read again and only the places of the points return, those that its dressing made (the slopes of roofs) never having left. An array goes when the chip has it, so what was never drawn stays in the page. The page lends only what it gets from this device (`keptFiles`, `offline.js`), so a square is back at once, and without a network.

An errand (`world.bringRound`) is a promise: true when the square under a spot and those round it that are out are ready, false when the one under the spot does not come, at once while the device is offline and else after its second failure, which every press counts anew; one beside the spot that fails holds nobody up. Follow me repeats its errand at each fix (`repeat`): that one leaves a square that failed to its wait and ends at once. The squares of an errand stay until the next one, and until the errand itself is over. `player.teleport` asks for 45 m round the spot, or 120 m where the landing rule (`outside`) looks for a place to stand; Walk from a view above asks before the mode changes.

When the answer is false a message says so and the visitor stays where they are. A move that still waits for its place after a second (`GOING_MS`, `viewer/player.js`) shows "Going there" until it ends, on the campus too, but not behind a film or the loading cover. Follow me shows its own words in place of both. A move that is called off, or that another one replaces, says nothing any more. A camera move that lands on a place (`viewer/camera.js`) asks for it too, and ends where it is when the answer is false.

`pickSure` (Walk from a view above, a double tap) brings the squares that the ray enters before its hit.

The offline store can drop a file after its square went out. Then the square is asked for again with growing waits, and at once when the network is back (`online`); a walker ends at its edge, and the same message says why (`atEdge`). Where a square is out, `roughGroundAt` gives the height of the town's land.

After a lost graphics context the squares that are out, and those that were and have only their places back, come whole again, on plain ground until then, and their trees stand all the time.

| State | Event | Next |
| --- | --- | --- |
| loading, and it stands | the download or the work on it failed | out, after `retryWait` |
| ready | light profile: 280 m (`LET`) or more from the visitor, and from the walker who still stands elsewhere while a place loads, drawn once, its file kept on this device, and the last errand does not need it | out |
| out | 240 m (`WALLS`) or less from the visitor, or an errand needs it | loading |
| out, loading while it stands, or ready and out before | the graphics context is lost | queued |

- **Order:** a square that an errand needs counts as one that somebody waits for by name.
- **`player.teleport`** resolves `null` also when the place in Bloomfield does not load: the visitor stays.
- **Follow me** keeps in `missing` why the walker could not be put down at the last fix, or nothing. The next fix asks again without a message. A later fix on ground that has left the page is a first one again, and one that comes during `placing` is placed before the walker is led. What stands on the view says "Going to where you are" until the walker stands there, or why they cannot, and only then "Following you".
- **The event `ground`** with `seen`: only the points of a square are back. The map stays, and a way that is drawn on the net of land heights there is laid anew.
