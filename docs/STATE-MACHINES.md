# State machines

How each flow in the viewer and the pipeline works now: its states, the events that move it, where the state lives and what happens on failure. Each area has a file of its own in `docs/areas/`, so that work in one area does not touch the text of another.

A change of a flow rewrites the text in the file of its area, in the same pull request. The files describe the present only; git history holds the past. Every line cites the code on `main`. This page changes only when a file comes or goes.

The mark **In flight (#n, owner)** names open work that is not on `main` yet. The mark goes when that work lands, and the text is rewritten to match.

| File | What it describes |
| --- | --- |
| [view.md](areas/view.md) | Camera modes, view owner, share links, button names |
| [walking.md](areas/walking.md) | Entering walk, the walking character, third person, the landing rule, unstick |
| [directions.md](areas/directions.md) | Follow me, walking directions, navigation display |
| [tour.md](areas/tour.md) | Tour |
| [films.md](areas/films.md) | Film, trailer, the other films |
| [menu.md](areas/menu.md) | Menu, controls, small map, what comes out on the view |
| [ground.md](areas/ground.md) | Walks, curbs and their joints |
| [places.md](areas/places.md) | Labels and places, finds |
| [rooms.md](areas/rooms.md) | Interiors and the glass rule, small rooms, cards |
| [weather.md](areas/weather.md) | Time, sun and panels, the bar for sun and weather, weather |
| [trees.md](areas/trees.md) | Trees |
| [trains.md](areas/trains.md) | Trains, ambient sound |
| [loading.md](areas/loading.md) | Tile loading, the start with its choice and its train, loading overlay, parts and pages, detail levels, offline cache |
| [drawing-speed.md](areas/drawing-speed.md) | The first step of a visit and the order of its files |
| [frames.md](areas/frames.md) | Frame loop |
| [town.md](areas/town.md) | Town build |
| [signs.md](areas/signs.md) | Words on signs |
| [build.md](areas/build.md) | Scripted build, export, site build, manifest |
| [pictures.md](areas/pictures.md) | Screenshots |
| [release.md](areas/release.md) | Review, merge and deploy, daily model release |
| [gaps.md](areas/gaps.md) | Implicit, duplicated and contradictory state |

Comments in the code name a heading, for example "Frame loop". The table says which file holds it.
