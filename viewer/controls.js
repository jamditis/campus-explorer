// Every control of the menu and every key, one row each: no page, no three.js (tests/controls.test.mjs). viewer/menu.js
// draws the rows; what each one does is the function of the same id in viewer/ui.js. A new control is a row and its function.

/**
 * `part`: the group of the menu it stands in; without one it has no button there
 * `icon`: lines on a grid of 24, in the colour of the words; `picture`: has one of its own, `viewer/walker-<id>.webp`
 * `key`: the key's code; `shown`: how the tip and the help write it; `help`: the help's words, where the button's do not do
 * `repeats`: holding the key goes on
 * `modes`: the modes it shows in, else all. In flight the speed stands in the room of the figures, so the card keeps its height
 * `places`: the places that have it, else all. Elsewhere it has no button, no key and no line in the help: no control but the places moves the visitor to another place
 * `state`: the event that says whether it is on, and its field
 * `opens`: the id of what it opens
 * `stays`: the card stays open after a press, so that one sees what it did; else the view it changed is what one wants to see
 */
export const CONTROLS = [
  // where am I
  { id: 'weather', words: 'Weather', part: 'now', state: ['sky', 'open'], opens: 'sky', icon: '<path d="M9 3v1.5M3 9h1.5M4.8 4.8l1 1M13.2 4.8l-1 1M6 11.3a3.4 3.4 0 1 1 6-3.1M9 19.5a3.3 3.3 0 0 1-.2-6.6 4.7 4.7 0 0 1 9-.5 3.6 3.6 0 0 1 .3 7.1z"/>' },
  // where do I want to go
  { id: 'montclair', words: 'Montclair', part: 'place' },
  { id: 'bloomfield', words: 'Bloomfield', part: 'place' },
  { id: 'way', words: 'Directions', stays: true, part: 'go', opens: 'menu-way', icon: '<path d="M5 20v-7a3 3 0 0 1 3-3h11m-4.5-5 5 5-5 5"/>' },
  { id: 'locate', words: 'My location', part: 'go', state: ['follow', 'on'], icon: '<path d="M20 4 4 11l7 2 2 7z" fill="currentColor"/>' },
  // how do I move
  { id: 'orbit', words: 'Orbit', part: 'mode', key: 'Digit1', shown: '1', help: 'Orbit, and again for the overview', icon: '<path d="M19.5 10A8 8 0 1 0 20 13M20.2 5v5h-5"/>' },
  { id: 'fly', words: 'Fly', part: 'mode', key: 'Digit2', shown: '2', icon: '<path d="M3 11.5 21 4l-6 16.5-3.5-7zM11.5 13.5 21 4"/>' },
  { id: 'walk', words: 'Walk', part: 'mode', key: 'Digit3', shown: '3', icon: '<path d="M13 4.7a.6.6 0 1 0 0-.01M11 9l-2.5 5H12l1.2 6M11 9l3.5 1.2 2.5 3.3M11 9 9 13.5M13 14l-3 6"/>' },
  // and as whom: the ids behind the first are those of viewer/avatar-math.js
  { id: 'eyes', words: 'Own eyes', stays: true, part: 'figure', modes: ['orbit', 'walk'], icon: '<path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z"/><circle cx="12" cy="12" r="3"/>' },
  { id: 'hawk', words: 'Hawk', stays: true, part: 'figure', modes: ['orbit', 'walk'], picture: true },
  { id: 'hawkette', words: 'Hawkette', stays: true, part: 'figure', modes: ['orbit', 'walk'], picture: true },
  { id: 'screech', words: 'Screech', stays: true, part: 'figure', modes: ['orbit', 'walk'], picture: true },
  // tools
  { id: 'names', words: 'Names', stays: true, part: 'tool', key: 'KeyL', shown: 'L', state: ['labels', 'on'], icon: '<path d="M4 5h9l7 7-8 8-8-8zM8.5 9.5h.01"/>' },
  { id: 'map', words: 'Map', stays: true, part: 'tool', key: 'KeyM', shown: 'M', state: ['hud:map', 'on'], icon: '<path d="M3.5 6.5 9 4l6 2.5L20.5 4v13.5L15 20l-6-2.5L3.5 20zM9 4v13.5M15 6.5V20"/>' },
  { id: 'trains', words: 'Trains', stays: true, part: 'tool', opens: 'menu-trains', icon: '<rect x="5" y="3.5" width="14" height="13.5" rx="3"/><path d="M5 11h14M8.5 14h.01M15.5 14h.01M8 17l-2.5 3.5M16 17l2.5 3.5"/>' },
  { id: 'measure', words: 'Measure', part: 'tool', key: 'KeyR', shown: 'R', state: ['measure', 'active'], icon: '<path d="M3 15.5 15.5 3 21 8.5 8.5 21zM7 11.5l2 2M10 8.5l2.7 2.7M13 5.5l2 2"/>' },
  { id: 'tour', words: 'Tour', part: 'tool', key: 'KeyG', shown: 'G', places: ['montclair'], state: ['tour', 'running'], icon: '<path d="M5 21V4m0 1h13l-2.8 4L18 13H5"/>' },
  { id: 'film', words: 'Film', part: 'tool', key: 'KeyN', shown: 'N', help: 'Film (any key or click stops it)', places: ['montclair'], state: ['cinema', 'running'], icon: '<rect x="3" y="7" width="12.5" height="10.5" rx="2"/><path d="m15.5 11 5.5-3v8.5l-5.5-3z"/>' },
  { id: 'link', words: 'Copy link', stays: true, part: 'tool', key: 'KeyK', shown: 'K', icon: '<path d="M9.7 14.3a4 4 0 0 0 5.7 0l3.2-3.2a4 4 0 0 0-5.7-5.7l-1.1 1.1M14.3 9.7a4 4 0 0 0-5.7 0l-3.2 3.2a4 4 0 0 0 5.7 5.7l1.1-1.1"/>' },
  { id: 'settings', words: 'Settings', stays: true, part: 'tool', opens: 'menu-settings', icon: '<path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2.2"/><circle cx="9" cy="17" r="2.2"/>' },
  // under Settings
  { id: 'overview', words: 'Overview', part: 'setting', key: 'KeyO', shown: 'O' },
  { id: 'top', words: 'Top view', part: 'setting', key: 'KeyT', shown: 'T' },
  { id: 'north', words: 'Face north', part: 'setting' },
  { id: 'fullscreen', words: 'Full screen', part: 'setting', state: ['fullscreen', 'on'], key: 'KeyF', shown: 'F' },
  { id: 'help', words: 'Controls', part: 'setting', key: 'Shift+Slash', shown: '?' },
  { id: 'info', words: 'About this map', part: 'about', opens: 'info', key: 'KeyI', shown: 'I' },
  // no button in the menu
  { id: 'figure', words: 'Own eyes or a character, on foot', key: 'KeyV', shown: 'V' },
  { id: 'find', words: 'Find a place', key: 'Slash', shown: '/' },
  { id: 'earlier', words: 'Earlier sunlight', key: 'BracketLeft', shown: '[', repeats: true },
  { id: 'later', words: 'Later sunlight', key: 'BracketRight', shown: ']', repeats: true },
  { id: 'sky', words: 'Next weather (in orbit, Shift+U goes back)', key: 'KeyU', shown: 'U' },
];

/** The tip of a button that has a key: its name and the key. */
export const tip = ({ words, shown }) => `${words} (${shown})`;

const BY_KEY = new Map(CONTROLS.filter(c => c.key).map(c => [c.key, c]));
/** The control of a key that went down. Shift alone makes another key only where a row asks for it. */
export const controlOf = ({ code, shiftKey }) => (shiftKey && BY_KEY.get(`Shift+${code}`)) || BY_KEY.get(code) || null;
