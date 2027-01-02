# Menu, small map and phone controls

How the menu, its controls, the hint of the move stick and the things that come out on the view behave. The code is the source; when it changes, this file changes in the same pull request.

## The menu

**The menu** (`#menu`, `viewer/ui.js`): shut or open. Shut, it stays there as a painted, transparent layer that is `inert`, so that the first opening has no slow frame on a phone. The button at the bottom (`#menu-call`) opens it, and while the menu, the bar for sun and weather or the start card is open the button shows a × and shuts that. A press on the view, Escape, a swipe down on the head of the card (a fifth of its height, or a flick) and most of its controls shut it too; a control that one may want to press again leaves it open (`stays`). A figure shuts it, so that one sees who walks; from the air it also starts the walk. Directions and Trains open a page in the frame of the card (`data-page`); Back and Escape lead from there to the card. For Trains the card is as high as its text. While open it sets `menu-open` on the body, and the prompts beside a train or a card wait. On a phone held upright it takes the screen down to its button, and the pictures of the places take what the rest leaves. On a narrow or low screen the search is in it, and while the search has the cursor the card stands at the top with the search alone (`finding`). On a wider one the search stands at the top left.

## The controls

**The controls** are drawn once by `viewer/menu.js` from the rows of `viewer/controls.js`: the weather of now, the two places, Directions and My location, the modes, the figures (Own eyes, Hawk, Hawkette, Screech), the views from above beside the modes, the tools, and in the last row Full screen, Controls and About; what a row does is the function of its id in `viewer/ui.js`. The keys and their lines in the help come from the same rows; on a device with a finger for a pointer the help shows what the fingers do in their place (`.by-touch` in `index.html`). A row's event says whether it is on, so a button never holds a state of its own. Orbit in orbit flies to the overview; the button of the place one is in leads to where its walks begin. Its picture says "Back to the start" when the menu opens on a visitor who is not on foot or is more than 40 m from there. Each control is in the menu of each place; Tour and Film show the place that one is in. The pill with the time and the weather (`#do-weather`) opens the bar for sun and weather; Trains opens the schedule and both station views when the train data arrives. Quality sits beside the other page controls and applies to both towns. Load full campus stands under About while there is something left to load (`detailWords`).

## Back and the keyboard of a phone

`viewer/phone.js`, on a device whose first pointer is a finger.

- **Back:** while the menu, the bar for sun and weather, the info, a card in the hand, a trip, the tour or the film is there (`isOpen`), a `CloseWatcher` takes the Back of the phone and sends Escape in its place. Escape leads from a page or the search of the menu to the menu, and from there to the view. With nothing open, Back leaves the page. A dialog (the help, the pile of cards) gets its Back from the browser. Back works where the browser has `CloseWatcher` (Chrome on Android): the address is replaced and never pushed (`writeHash`), so the history has no step to go back to, and Safari on iPhone has no such event.
- **The keyboard:** `--keyboard` holds the height that it covers (from `visualViewport`, 0 under 80 pixels: the bar of the browser), and the search and Directions end above it.

## The hint of the stick

**The hint of the stick** (`viewer/stick-hint.js`, the times in `viewer/stick-hint-math.js`): off, out or learned, on a device whose first pointer is a finger. On foot, with the walker on the ground and nothing else open or moving the view, the stick of `viewer/input.js` comes out by itself at the lower left 1.2 s after the last touch, its knob goes up and back three times, and it goes (`animationend`). It comes again after 12 s without a touch. Any touch or key ends it at once, and the same touch already steers. The first step with the stick (`player:walks`) makes it learned for good (`campus-stick` in local storage). With reduced motion it stands still with an arrow up.

**The hint of the wings** (`viewer/ui.js`): the first jump of a character on a device says "Jump again in the air to glide", and `campus-wings-hint` in the browser's storage keeps it from a second time.

## What comes out

**What comes out** (`viewer/out.js`, rows in `viewer/out-math.js`): a thing that is on shows on the view, and leaves when it goes off: at the top the next step of the directions, "Following you" and the compass, at the bottom the stop of the tour. Each is off, out or waiting: at most two stand at the top, by `order`, and the next one waits until there is room. One comes and goes in 160 ms; one that stands beside it glides to its new place in 180 ms; with reduced motion both are at once. The compass has no end of its own: it comes out when the visitor has turned the view 20 degrees (not the tour, the film or a flight to a place) and goes 2 s after the last turn (`linger`), not while the pointer or the keyboard is on it, and not while the small map on the screen or follow me shows the way. The scale comes out in the same manner after a zoom, beside the map.

## The small map

`viewer/hud.js` draws the frame, `viewer/map-draw.js` the lines. It is on from the first visit; the Map button, key M and its cross put it away, and the choice is kept (`localStorage`). A tap on it moves the view; a tap on a sign (within 18 pixels, `signs` of the drawn map) goes to the place that it stands for, on foot before its front, also when the sign of the station waits at the rim. A tap on its N (`.hud-map-north`, 44 by 44 pixels) turns the view north, as a tap on the compass does when the map is off. On foot and in flight a finger that drags from the map or the N steers as on the view.

## The touch controls

`viewer/input.js` shows the buttons (Jump on foot; Fly up and Fly down in flight) while a finger steers. A device whose first pointer is a finger has them before the first touch; a key or a mouse puts them away, a touch brings them back.

A finger that looks round takes the view with it, on foot and in flight, as in the view from above. The two buttons of a flight have 0.4 of its speed (`RISE` in `viewer/player.js`).

## A tap on foot

`viewer/stroll.js` (the steps in `viewer/stroll-math.js`) walks to what a finger taps: none, going, turning.

```mermaid
stateDiagram-v2
  [*] --> none
  none --> going: a tap on the view, on foot, with the menu and the weather closed; the spot is the ground, 0.9 m before a wall or a thing, or 1.2 m before the card that the walker has noticed when the finger is within 72 pixels of it or of the specks over it
  going --> none: there, or 0.5 s without getting 0.2 m nearer; the next touch, the stick, a key, another mode or place, a card picked up
  going --> turning: there, before a card
  turning --> none: the view is on the card
```

- It goes 60 m at the most, and runs while the spot is more than 9 m away, until 4 m before it. The view comes round on the way, unless the visitor turns it. With reduced motion it stays as it is, and is on a card at once on arrival.
- `input.steer` is its place in the frame: it moves the walker by the same intent as the stick, so walls, doors and stairs count. It does not teach the stick (`input.sticks`, `viewer/stick-hint.js`).
- The statues of Street Crossing and the Red Hawk tell their name (`NAMES`, by the name of the part in the model).
- A wall tells the name of its building, and the year it opened where `viewer/places.json` has it (`app.hallAt`, from the outlines of the small map).
- A ring (`.tap-dot`) shows where the finger was.


## The credit

`#credit` names the sources of the map. On a phone it stands at the top, centered, for five seconds after the first view or until the first touch of the view; then it is at the foot of the menu. While it stands there, `.out-top` has room for it, and the map and the messages follow through `--out-end`. On a computer it stands at the bottom right.
