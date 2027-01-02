// Montclair State University campus: static three.js viewer (no build step).
// Entry point: builds the renderer and the shared `app` object, runs the frame loop and wires the
// modules in viewer/. The contract between modules is in docs/VIEWER.md.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { createLook } from './look.js';
import { createHold } from './viewer/hold.js';
import { createWorld } from './viewer/world.js';
import { createPictures } from './viewer/pictures.js';
import { createParts } from './viewer/parts.js';
import { createScenery } from './viewer/scenery.js';
import { createSky } from './viewer/sky.js';
import { createWeather } from './viewer/weather.js';
import { createWeatherNow } from './viewer/weather-now.js';
import { createClock } from './viewer/clock.js';
import { createInput } from './viewer/input.js';
import { createPlayer } from './viewer/player.js';
import { createDoors } from './viewer/doors.js';
import { createClocks } from './viewer/clocks.js';
import { createBeacons } from './viewer/beacons.js';
import { createCamera } from './viewer/camera.js';
import { createOut } from './viewer/out.js';
import { createUI } from './viewer/ui.js';
import { startTips } from './viewer/tips.js';
import { createFollow } from './viewer/follow.js';
import { createRoute } from './viewer/route.js';
import { createNav } from './viewer/nav.js';
import { createSound } from './viewer/sound.js';
import { CAMPUS, convergenceDeg, gridToTrueBearing } from './viewer/geo.js';
import { sunPosition, zonedDate, zonedParts } from './viewer/sun.js';
import { bringOr, fetchJson } from './viewer/fetching.js';
import { closedDoor, parseRooms, roomPlaces, walkStartY } from './viewer/rooms-math.js';
import { flightLimit, clampToLimit } from './viewer/flight-math.js';
import { southWestOffset } from './viewer/labels-math.js';
import { floorPose } from './viewer/pose-math.js';
import { BUILT, LAYER, SUNK, TOWN_LAND, landIn, surfacesDown, walkable } from './viewer/ground-math.js';
import { createViewOwner } from './viewer/view-owner.js';
import { startOffline } from './viewer/offline.js';
import { createPhone } from './viewer/phone.js';
import { startupProfile, softwareRendererHint } from './viewer/startup-profile.js';
import { followsDate } from './viewer/season-math.js';
import { createStartupRenderer } from './viewer/startup-error.js';
import { counted } from './viewer/draw-count.js';
import { atRest, createPace, createTicker } from './viewer/pace.js';
import { glideShare, pictureShift, GLIDE_END, SEEN_PX, orbitNear } from './viewer/glide-math.js';
import { createLanding } from './viewer/landing.js';
import { createAway } from './viewer/away.js';
import { viewCentre } from './viewer/bloomfield-math.js';
import { FOG_Y } from './viewer/weather-math.js';
import { createProps } from './viewer/props.js';
import { walkerOf } from './viewer/avatar-math.js';
import { createEvents } from './viewer/events.js';
import { createAreas } from './viewer/areas.js';

const params = new URLSearchParams(location.search);
const canvas = document.getElementById('canvas');
const renderer = createStartupRenderer(
  () => new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance', preserveDrawingBuffer: params.has('capture') }),
  document, () => location.reload(),
);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.debug.checkShaderErrors = params.has('shaders'); // reading each program's log makes the page wait for the graphics chip; the tests ask for it
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(50, 1, 0.5, 33000);
camera.position.set(180, 480, 420);
const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true; controls.maxPolarAngle = Math.PI * 0.495;
controls.minDistance = 3; controls.maxDistance = 6000; controls.screenSpacePanning = false;
controls.target.set(-80, 130, -160);

// ---- the startup profile ----
const saved = (() => { try { return localStorage.getItem('campus-quality'); } catch { return null; } })();
const phone = matchMedia('(pointer: coarse)').matches && Math.min(screen.width, screen.height) < 820;
const startup = startupProfile({
  lite: params.get('lite'), phone, memory: navigator.deviceMemory, cores: navigator.hardwareConcurrency,
  renderer: params.has('lite') ? '' : softwareRendererHint(renderer.getContext()),
  quality: params.get('quality'), saved,
});

// ---- the shared app object ----
const FOV = { orbit: 50, fly: 60, walk: 68 }, NEAR = { orbit: 0.5, fly: 0.3, walk: 0.1 }; // each mode's lens (degrees) and near plane (m)
// The campus opens as it is in Montclair now: the clock's sun (viewer/clock.js) and the National Weather Service's sky
// (viewer/weather-now.js). With ?live=0 (checks, stills, films) it opens in this light under a clear sky and asks nobody:
// a real afternoon, 22 September 2026, 2:45 pm in Montclair, with the sun in the south-west, about 41° up.
const DEFAULT_TIME = { year: 2026, month: 9, day: 22, hour: 14, minute: 45 };
const app = {
  THREE, renderer, scene, camera, canvas, controls,
  state: { mode: 'orbit', view: 'first', ready: false, complete: false },
  bounds: new THREE.Box3(),
  places: [], home: null, limit: null, rooms: { volumes: [], rooms: [] }, roomPlaces: [], land: FOG_Y, modelDate: null,
  live: params.get('live') !== '0', // open as it is now
  time: { date: zonedDate(DEFAULT_TIME), preset: true, live: false },
  season: followsDate(params.get('season')), // the trees by the day shown (viewer/scenery.js followSeason); off, they stand in their summer green
  // lite profile on a battery at 20 % or less and not charging (Battery API, below); read when asked, so a
  // profile change counts at once
  get batteryLow() { return lowCharge && app.world.profile === 'lite'; },
  ...createEvents(), // on, off, emit: a fault of one listener stays with it
  /**
   * Ask for a redraw. `lazy` is for changes that can wait a moment (a tile arrived while the view is still):
   * on a GPU that needs more than SLOW_FRAME_MS per frame the redraw is put off for a few frame times, so
   * that drawing each arriving tile does not hold up the tiles behind it.
   */
  invalidate(lazy = false) {
    if (lazy && frameMs > SLOW_FRAME_MS) lazyAt ||= performance.now() + Math.min(LAZY_MAX_MS, frameMs * 6);
    else { dirty = Math.max(dirty, lazy ? 1 : 2); loop.rouse(); }
  },
  /**
   * Ask for one plain frame, like the idle sway's (no forced cull): for something that moves by itself, a train. On a
   * GPU that needs more than SLOW_FRAME_MS per frame most of the time stays free for loading and input: then it
   * answers false, and the caller asks again.
   */
  redraw() {
    if (dirty > 0) return true;
    if (frameMs > SLOW_FRAME_MS && performance.now() - drawnAt < frameMs * 4) return false;
    dirty = 1; swayFrame = true; loop.rouse();
    return true;
  },
  focus(out = new THREE.Vector3()) { return out.copy(app.state.mode === 'orbit' ? controls.target : app.state.mode === 'walk' ? app.player.focus : camera.position); },
  heading() { camera.getWorldDirection(_v); return gridToTrueBearing(THREE.MathUtils.radToDeg(Math.atan2(_v.x, -_v.z)), CAMPUS.lat, CAMPUS.lon); },
  hold: createHold(startup.profile === 'lite'), // downloads the first view does without; ui.js opens it
  covered: false, // the loading overlay (ui.js) or the film's still in a join (cinema.js) hides the view: nothing is drawn
  instead: null, // draws in the world's place while it is set: a card in the hand (viewer/card-held.js)
  isIdle: () => performance.now() - lastMove > 400,
  /** `hold`: until the next one, or until toast('', { ends: text }), which leaves any other. */
  toast(text, { hold = false, ends = null } = {}) { app.emit('toast', { text, hold, ends }); },
  /** Tell a screen reader what the screen already shows elsewhere (no toast). */
  say(text) { app.emit('say', { text }); },
};
const _v = new THREE.Vector3();
let dirty = 2, lastMove = 0;
const SLOW_FRAME_MS = 80, LAZY_MAX_MS = 20000;
let frameMs = 16, lazyAt = 0, drew = false, drawnAt = 0; // smoothed time of a drawn frame; when a lazy redraw is due
const pace = createPace({ fixed: params.has('capture') }); // how often and how sharp the loop draws
const loop = createTicker({ pace, run, idle: idles });

app.parts = createParts(renderer, scene);
app.pictures = createPictures({ changed: () => app.invalidate(true) });
app.look = createLook(renderer, scene, camera, lazy => app.invalidate(lazy), app.hold, app.parts, app.pictures);
const nightSky = createSky(app);
const scenery = createScenery(app);
app.world = createWorld(app, scenery.prepare, root => { scenery.release(root); app.look.forget(root); app.doors.forget(root); app.clocks.forget(root); });
app.input = createInput(canvas, document.getElementById('overlay'));
app.player = createPlayer(app);
app.doors = createDoors(app); // entrance doors that open in walk mode
app.clocks = createClocks(app); // the tower clocks show the time of the campus
const cam = createCamera(app);
/**
 * Ease the camera to a pose (viewer/camera.js; `land: true` adds the landing step). `by` names the module that
 * asked, so others can tell their own moves from a new one.
 */
app.flyTo = (pose, opts = {}) => {
  app.view.moved(opts.by ?? null);
  app.emit('fly', { by: opts.by ?? null }); loop.rouse();
  return cam.flyTo(pose, opts);
};
/**
 * Who drives the view (viewer/view-owner.js, docs/STATE-MACHINES.md "View owner"): null (the user), 'tour', 'film',
 * 'follow' or 'ride'. Taking it stops the owner before and stops any eased move with its landing (cam.cancel); a
 * move, a mode switch or input on the view that the owner did not make gives it back to the user. Emits `view`.
 */
app.view = createViewOwner({ cancel: () => cam.cancel(), changed: d => app.emit('view', d) });
// input on the view: the user takes it (the tour and the film stop; follow me, which the user works in, stays) and any
// move or landing under way stops
for (const type of ['pointerdown', 'wheel', 'touchstart']) canvas.addEventListener(type, () => app.view.input(), { passive: true });
/** Stop any camera move without touching the pose, for modules that place the camera themselves. */
Object.defineProperty(app, 'gliding', { get: () => cam.busy }); // an eased move is under way
app.cancelFly = (by = null) => { app.view.moved(by); app.emit('fly', { by }); cam.cancel(); };
app.treesIn = () => { scenery.trees.layLists(); return scenery.trees.cardsSettled; }; // the pictures of the trees, and those whose list came: the first view shows them, whatever they stand for later
app.townIn = () => app.world.townIn && (app.world.profile === 'lite' || scenery.farTreesIn); // the town round the campus, its houses and trees
/** Tree crowns near (x, z) (trees.js crownsNear): the film's clearance checks. */
app.treesNear = (x, z, r) => scenery.trees.crownsNear(x, z, r);
/** The trunks near (x, z) that stop a walker (trees.js trunksNear). */
app.trunksNear = (x, z, r) => scenery.trees.trunksNear(x, z, r);
Object.defineProperty(app, 'treesChanges', { get: () => scenery.trees.changes }); // counts up when trees come or go
let lens = null; // the film's own lens, degrees; null: the mode's
/**
 * A lens (degrees) and near plane (m) of the film's own, at once; null gives the mode's back, with `ease` over about half
 * a second. A long lens needs a far near plane, or things a few centimetres over the ground flicker in the distance.
 */
app.setLens = (deg, { near = 0.3, ease = false } = {}) => {
  const n = deg === null ? NEAR[app.state.mode] : near;
  if (deg === lens && n === camera.near) return;
  lens = deg; camera.near = n;
  if (deg !== null || !ease) camera.fov = fov = deg ?? FOV[app.state.mode];
  camera.updateProjectionMatrix();
};
/** Trees, levels, grass and shadows for the camera as it is now, not at the next 250 ms refresh (a cut in the film). */
app.refreshView = () => { camera.updateMatrixWorld(); scenery.refresh(performance.now()); };
/** The weather (viewer/weather.js): clear until someone sets it. set(name, { seconds, by }), event 'weather'. */
app.weather = createWeather(app, { trees: scenery.trees, sky: nightSky });
createBeacons(app); // the red lamps of the TV tower flash
/** The weather in Montclair now (viewer/weather-now.js): follow() until someone sets another; event 'weather:now'. */
app.weatherNow = createWeatherNow(app);

// ---- sun ----
/**
 * Move the sun to its real position for an instant (a Date). `preset` marks the default light, `live` the clock's
 * (viewer/clock.js). `step`: one of many small moves in a row, once a frame (the film's time lapse): no fresh shadow map
 * of its own, and the menu and the sound do not follow.
 */
app.setTime = (date, { preset = false, live = false, step = false } = {}) => {
  app.time = { date, preset, live };
  const { azimuth, elevation } = sunPosition(date, CAMPUS.lat, CAMPUS.lon);
  // the model's -Z axis is grid north, which sits a fraction of a degree east of true north
  const { hour, minute } = zonedParts(date), bearing = THREE.MathUtils.degToRad(azimuth - convergenceDeg(CAMPUS.lat, CAMPUS.lon)), el = THREE.MathUtils.degToRad(elevation);
  app.look.setSun(_v.set(Math.sin(bearing) * Math.cos(el), Math.sin(el), -Math.cos(bearing) * Math.cos(el)), elevation, hour + minute / 60, { step });
  app.sun = { azimuth, elevation };
  app.emit('sun', { azimuth, elevation, date, preset, live, step }); if (!step) app.invalidate();
};
app.resetTime = () => app.setTime(zonedDate(DEFAULT_TIME), { preset: true });
/** The trees by the day that is shown (on, as the page opens), or in their summer green (a link with s=1, ?season=0). Event 'season' { on }. */
app.setSeason = on => { app.season = !!on; const done = scenery.followSeason(); app.emit('season', { on: app.season }); return done; };
Object.assign(app, createClock(app)); // followTime(): the time it is now, and on with the clock; putTime(time)
/** The time and the weather the campus opens with, `app.live` or not. Nothing happens when it has them. */
app.openTime = () => { if (app.live) app.time.live || app.followTime(); else app.time.preset || app.resetTime(); };
app.openWeather = opts => { if (app.live) app.weatherNow.follow(opts); else if (app.weather.name !== 'clear' || app.weather.state.wet || app.weather.state.white) app.weather.set('clear', opts); };

// ---- size and quality ----
let tall = innerHeight; // kept: to read it in each picture makes the browser lay the page out first
function resize() {
  const w = innerWidth, h = tall = innerHeight;
  renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); app.look.resize();
  if (phone) controls.rotateSpeed = h / Math.max(w, h); // OrbitControls turns by the height: a finger turns the view as far on a phone that is held sideways
  app.emit('resize', { width: w, height: h }); app.invalidate();
}
addEventListener('resize', resize);
app.setQuality = name => {
  if (!['low', 'medium', 'high'].includes(name)) name = 'medium';
  app.look.applyQuality(name); pace.reset();
  try { localStorage.setItem('campus-quality', name); } catch { /* private mode */ }
  resize(); app.emit('quality', { name });
};

// ---- views ----
function framing() {
  const b = app.bounds, c = b.getCenter(new THREE.Vector3()), s = b.getSize(new THREE.Vector3());
  const floor = isFinite(b.min.y) ? b.min.y : 110;
  return { c, floor, span: Math.max(s.x, s.z) || 800 };
}
app.overviewPose = () => {
  const { c, floor, span } = framing(), r = span * 0.5;
  return { position: new THREE.Vector3(c.x + r * 0.55, floor + r * 0.62, c.z + r * 0.85), target: new THREE.Vector3(c.x, floor + 25, c.z) };
};
app.topPose = () => {
  const { c, floor, span } = framing();
  return { position: new THREE.Vector3(c.x, floor + span * 1.05, c.z + 0.01), target: new THREE.Vector3(c.x, floor, c.z) };
};
/** Fly to a place from places.json, keeping the current heading so the move is easy to follow. */
app.goToPlace = (place, opts) => {
  if (place.kind === 'room') return goToRoom(place, opts);
  if (!app.away) app.world.prioritize(place.x, place.z);
  app.emit('place', { place });
  return app.flyTo(app.placePose(place), { ...opts, land: true });
};
/** A place picked by its label: a walker is shown the way there, from anywhere else the view flies to it, a flight goes on there, and a second pick sets the visitor down before it. */
let going = null, picked = null, flew = false; // going: the place that the view goes to; flew: the glide to the place picked last began in flight
app.on('place', ({ place }) => { going = place; if (place !== picked) { picked = null; flew = false; } });
app.pickPlace = async place => {
  const { mode } = app.state; if (mode === 'walk') return app.walkTo(place);
  const at = mode === 'fly' ? camera.position : controls.target, near = (place.r || 20) + 20 + (mode === 'fly' ? Math.max(70, (place.r || 20) * 2.4) : 0);
  const again = picked === place && Math.hypot(at.x - place.x, at.z - place.z) < near; picked = place;
  if (again && place.kind !== 'room') return app.standBefore(place);
  const fly = flew = mode === 'fly' || flew, ok = await app.goToPlace(place);
  if (picked !== place) return ok;
  flew = false; if (ok && fly && app.state.mode === 'orbit') await app.setMode('fly');
  return ok;
};
/**
 * Walk to a place from any mode. From a view that looks at the place itself, or a wide one, the walk begins at the
 * start of the campus or of the town; else where the view looks.
 */
let walkAsked = 0;
app.walkTo = async place => {
  const my = ++walkAsked;
  if (app.state.mode !== 'walk') {
    const at = app.state.mode === 'orbit' ? controls.target : camera.position;
    if (Math.hypot(at.x - place.x, at.z - place.z) < (place.r || 20) + 60) await app.walkIn(); else await app.setMode('walk');
    if (app.state.mode !== 'walk') return null; // a newer move took the view
  }
  if (my !== walkAsked) return null; // another place was picked on the way down
  return app.route.go(place);
};
/** Stand on foot before a place, on the ground, looking at it. */
app.standBefore = async place => {
  app.emit('place', { place });
  const { x, z } = place, there = () => { if (going === place && app.state.mode === 'walk') app.emit('before', { place }); };
  if (app.state.mode !== 'walk') { if (await app.goToPlace(place, { duration: 0 })) { await app.setMode('walk'); there(); } return; }
  app.view.take(null, 'move'); app.cancelFly(); app.route.clear(); // follow me and the way to somewhere else end here
  let to = null;
  const ok = await app.player.teleport(x, z, null, { outside: async () => { await landing.bring(); return to = await landing.spot(x, z, null); } });
  if (ok === false) app.toast('Nothing to stand on there'); else if (ok) { if (to?.face) app.player.faceToward(to.face.x, to.face.z); there(); }
};
/** Off the train before a place: on foot on the ground, before its front where it has one, looking at it. A room: inside it. */
app.arriveAt = async place => {
  if (place.kind === 'room') return app.goToPlace(place, { duration: 0 });
  app.emit('place', { place }); let to = null, stood = false; const { x, z } = place; // stood: this arrival put the walker down, and no newer move did
  await app.setMode('walk', { at: { x, y: null, z }, put: async () => stood = await app.player.teleport(x, z, null, { outside: async () => { await landing.bring(); return to = await landing.arrival(x, z); } }) });
  if (stood && to?.face) app.player.faceToward(to.face.x, to.face.z);
};
/** A square has come in under the walker (bloomfield.js): on its ground, and not in a house. */
app.settle = () => app.player.settle(at => (landing.stands(at.x, at.y, at.z) ? null : landing.spot(at.x, at.z, null)));
/** To what the search found (viewer/find.js): on foot before it, or a view of it. In the other place (`map`, null the campus) always on foot: the train's doors open on the ground. */
app.goToFound = async (place, { map = null, walk = app.state.mode === 'walk' } = {}) => {
  if ((app.away ?? null) === map) return walk && place.kind !== 'room' ? app.standBefore(place) : app.goToPlace(place); // the flight to a room ends on foot in it
  const stand = () => app.arriveAt(place);
  return map ? app.toBloomfield({ at: place, stand }) : app.toMontclair(undefined, stand, place);
};
/**
 * Where a move to a place ends: looking at its ground from 70 m or more, along the current heading, or
 * from the south-west (`southwest`, the tour). The ground is a first guess (collision that is already
 * built, else the full lookup where the tiles are in, else the last detail level, within 1 m, else the usual
 * height of the land there); `land` corrects it on arrival.
 */
app.placePose = (place, from = 'heading') => {
  const w = app.world;
  const y = w.groundAt(place.x, place.z, null, { builtOnly: true }) ?? (w.isLoaded(place.x, place.z) ? w.groundAt(place.x, place.z) : null) ?? w.roughGroundAt(place.x, place.z) ?? place.floor ?? app.land;
  const target = new THREE.Vector3(place.x, y, place.z);
  if (from === 'southwest') { const o = southWestOffset(place.r); return { target, position: target.clone().add(new THREE.Vector3(o.dx, o.dy, o.dz)) }; }
  const { foot } = place, dist = foot ? Math.max(45, place.r * 2.4) : Math.max(70, (place.r || 20) * 2.4);
  if (foot && Math.hypot(foot.x - place.x, foot.z - place.z) > 3) _v.set(place.x - foot.x, 0, place.z - foot.z); // its street side
  else camera.getWorldDirection(_v); _v.y = 0; if (_v.lengthSq() < 1e-4) _v.set(0, 0, -1);
  const position = target.clone().addScaledVector(_v.normalize(), -dist * 0.8); position.y += dist * 0.6;
  return { position, target };
};
/** A room (viewer/rooms.json): glide to eye height on its floor, then stand there in walk mode, looking into the room. */
async function goToRoom(room, opts) {
  const at = new THREE.Vector3(room.x, room.y, room.z), eye = at.clone().setY(room.y + 1.65);
  if (room.face) _v.set(room.face[0] - room.x, 0, room.face[1] - room.z); else camera.getWorldDirection(_v);
  _v.y = 0; if (_v.lengthSq() < 1e-4) _v.set(0, 0, -1); _v.normalize();
  app.world.prioritize(room.x, room.z); app.emit('place', { place: room });
  // the target sits a little low: orbit controls do not look up
  const ok = await app.flyTo({ position: eye, target: eye.clone().addScaledVector(_v, 4).setY(eye.y - 0.3) }, opts);
  if (ok) await app.setMode('walk', { at });
  return ok;
}
/**
 * Where a visitor starts walking (Montclair on the start card, the home screen, the button of the place in the menu): on the paved
 * plaza by Cole Hall, facing the open arcade and its white figures, with the plaza leading on. Chosen from eye-level renders.
 * Null where the campus has no tile there (?tiles=n).
 */
// facing the Street Crossing figures (about 38 degrees right of the plaza's axis), so they are in view at 390 x 844
const SPAWN = { x: -168, z: 78, face: { x: -196, z: 91 } };
app.spawn = () => (app.world.tileAt(SPAWN.x, SPAWN.z) ? SPAWN : null);
/**
 * The first view of a first visit (the welcome): from the south-west, over the stadium, at Kasser Theater and Susan
 * A. Cole Hall with the afternoon sun on their faces, the rest of the campus behind. Chosen from renders. The
 * overview where the campus has no tile there (?tiles=n).
 */
app.arrivalPose = () => (!app.away && app.world.tileAt(-150, 50)
  ? { position: new THREE.Vector3(-390, 250.7, 280), target: new THREE.Vector3(-150, 140.7, 50) }
  : app.overviewPose());
/**
 * The view of a link (permalink.js decodeView) in the place that is shown, at once. False when it holds none. A walk or a
 * flight sets its pose directly: the orbit controls would clamp an upward look and move the camera.
 */
app.goToView = async ({ mode, position, target }) => {
  if (!position || !target) return false;
  const eye = new THREE.Vector3(...position), aim = new THREE.Vector3(...target);
  if (eye.distanceTo(aim) < 0.5) return false;
  // go through orbit so the pose is not overwritten by the fly or walk controller on the next frame
  if (app.state.mode !== 'orbit') app.setMode('orbit');
  if (mode === 'fly' || mode === 'walk') {
    app.cancelFly(); camera.position.copy(eye); controls.target.copy(aim); camera.lookAt(aim); app.invalidate();
    await app.setMode(mode, mode === 'walk' ? { at: eye.setY(eye.y - 1.65) } : undefined);
  } else await app.flyTo({ position: eye, target: aim }, { duration: 0 });
  return true;
};
let opens = 0;
/** The view of a link, in its own place: the visitor goes there first. A trip under way ends before, and of several links the last counts. `opens`: the link that opens the page; behind another trip, which lifts the loading cover, it is a link like any other. */
app.openView = async (view, { opens: page = false } = {}) => {
  const my = ++opens, under = page && !app.travelling; while (app.travelling) await trip.catch(() => {});
  if (my !== opens) return;
  const { place = null, mode, position, target } = view, here = (app.away ?? null) === place, at = viewCentre(view);
  // a link with a place and a mode from above, but no spot, shows all of the place
  const pose = () => { if (position && target) return view; const p = app.overviewPose(); return { mode, position: p.position.toArray(), target: p.target.toArray() }; }, all = () => app.goToView(pose());
  const stand = position && target ? () => app.goToView(view) : mode === 'orbit' || mode === 'fly' ? all : null;
  if (here) { await stand?.(); return; }
  // the train's doors open on the ground: a view from above begins on the platform, and the eye goes up from there. Without a train (`under`) the page opens on the view
  const rises = stand && mode !== 'walk' && !under, foot = rises ? null : stand, from = app.away ?? null;
  if (place) await app.toBloomfield({ at: rises ? null : at, stand: foot, opens: under }); else await app.toMontclair(undefined, foot, foot && at);
  if (!rises || my !== opens || app.travelling || (app.away ?? null) === from) return; // another link, another trip, or a trip that was called off
  const up = pose(); if (await app.flyTo({ position: new THREE.Vector3(...up.position), target: new THREE.Vector3(...up.target) }) && mode === 'fly' && my === opens) await app.goToView(up);
};
/** Glide down to eye level at the spawn (or go straight there: `glide: false`), then walk from there facing its landmark. */
app.walkIn = async ({ glide = true } = {}) => {
  const s = app.spawn();
  if (!s) return app.setMode('walk');
  const w = app.world; w.prioritize(s.x, s.z);
  const g = s.y ?? w.groundAt(s.x, s.z, null, { builtOnly: true }) ?? (w.isLoaded(s.x, s.z) ? w.groundAt(s.x, s.z) : null);
  if (g !== null && glide) { // glide: false, straight to eye level (from under the opening poster, ui.js)
    const eye = new THREE.Vector3(s.x, g + 1.65, s.z), ahead = _v.set(s.face.x - s.x, 0, s.face.z - s.z).normalize();
    // the target sits a little low: orbit controls do not look up
    if (!await app.flyTo({ position: eye, target: eye.clone().addScaledVector(ahead, 4).setY(eye.y - 0.3) }, { duration: 2.4, lift: 0.05 })) return;
  }
  await app.setMode('walk', { at: { x: s.x, y: g, z: s.z } }); // y null: the top surface there
  // only a walker who stands at the spawn: a mode change or a newer move may have cancelled or replaced this one
  const p = app.player.position;
  if (app.state.mode === 'walk' && app.player.placed && !app.player.busy && Math.hypot(p.x - s.x, p.z - s.z) < 2) app.player.faceToward(s.face.x, s.face.z);
};
app.overview = opts => app.flyTo(app.overviewPose(), opts);
app.topView = opts => app.flyTo(app.topPose(), opts);

// ---- modes ----
const LEVEL = -0.26; // radians: as far down as a walker looks who came on foot from above, 15 degrees
const WIDE_M = 200; // an orbit view this far from its centre is a wide one (the welcome's is about 350 m)
const NOSE_M = 4; // a walker dropped with a wall this close ahead turns to the most open way
/** A walker just dropped facing a wall close ahead: turn, level, toward the farthest clear way of 16. */
function faceOpen() {
  const p = app.player.position, eye = new THREE.Vector3(p.x, p.y + 1.5, p.z);
  camera.getWorldDirection(_v).setY(0);
  if (_v.lengthSq() < 1e-6) _v.set(0, 0, -1);
  _v.normalize();
  const clear = dir => app.world.raycast(eye, dir, 40, { builtOnly: true })?.distance ?? 40;
  if (clear(_v) >= NOSE_M) return;
  let best = -1, bx = 0, bz = 0;
  for (let i = 0; i < 16; i++) {
    const a = i / 16 * Math.PI * 2, d = clear(_v.set(Math.sin(a), 0, Math.cos(a)));
    if (d > best) { best = d; bx = _v.x; bz = _v.z; }
  }
  app.player.faceToward(p.x + bx, p.z + bz);
}
/** Switch between orbit, fly and walk. Walk drops you where the middle of the view points, or at the spot `at`; `put()`: who asks puts the walker down there, and it resolves as player.teleport. */
app.setMode = async (mode, { at = null, put = null } = {}) => {
  // a walk to a given spot (a share link on scene:ready) waits for rooms.json, asked on scene:start, before anything
  // changes, so closedDoor below knows the closed buildings (app.rooms starts empty); a later mode change wins
  const ask = app.modeAsk = (app.modeAsk ?? 0) + 1;
  if (mode === 'walk' && at && app.roomsReady) {
    at = { x: at.x, y: at.y, z: at.z }; await app.roomsReady;
    const look = camera.quaternion.clone(); await app.smallRooms?.wait(at);
    if (ask !== app.modeAsk) return;
    camera.quaternion.copy(look); // the orbit controls lower an upward look meanwhile
  }
  const from = app.state.mode;
  if (mode === from && !at) return;
  const middle = () => { const r = canvas.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }; let met = null;
  // from a wide view (the welcome's, the overview) the middle of the view is no place anyone chose, often a wall far
  // off: walk in at the spawn instead, as Montclair on the start card does
  if (mode === 'walk' && !at && from === 'orbit' && app.view.owner === null && app.spawn() && !landing.here(controls.target)
    && camera.position.distanceTo(controls.target) > WIDE_M) return app.walkIn();
  if (mode === 'walk' && app.away && from !== 'walk') { // in a town what the visitor will stand on has to be in the page first: else the view stays as it is
    met = !at && from === 'orbit' && !landing.here(controls.target) ? await app.world.pickSure(...middle()) : null; if (met === false && ask === app.modeAsk) { app.player.sayMissing(); return; }
    const to = at ?? met?.point ?? (from === 'orbit' ? controls.target : camera.position);
    if (ask !== app.modeAsk || !app.away || !await app.player.bringHere(to.x, to.z, true) || ask !== app.modeAsk) return;
  }
  app.view.mode(mode); // an owner that runs in another mode gives the view back first
  cam.cancel(); app.player.stop();
  if (mode === 'orbit') {
    // keep looking at what was ahead instead of snapping back to the old orbit centre
    camera.getWorldDirection(_v);
    const hit = app.world.raycast(camera.position, _v, 400, { builtOnly: true });
    controls.target.copy(camera.position).addScaledVector(_v, hit ? Math.max(8, hit.distance) : 60);
  } else app.player.lookFromCamera(mode === 'walk' && !at && !put ? LEVEL : undefined); // who comes down from above sees the place, not the ground before the feet
  app.state.mode = mode;
  controls.enabled = mode === 'orbit';
  app.input.setEnabled(mode !== 'orbit'); if (mode !== 'orbit') app.input.setMode(mode);
  camera.near = NEAR[mode];
  app.player.avatar.visible = mode !== 'orbit' && app.state.view === 'third';
  app.emit('mode', { mode, view: app.state.view }); app.invalidate();
  if (mode === 'walk') {
    let spot = at;
    if (!spot) {
      const hit = app.away ? met : from === 'orbit' && !landing.here(controls.target) ? app.world.pick(...middle()) : null;
      spot = hit ? hit.point : from === 'orbit' ? controls.target : camera.position;
    }
    // inside a closed building (an old share link, a pick through its glass): start at its door
    const door = app.away || put ? null : closedDoor(app.roomsLoaded ?? app.rooms, spot.x, spot.z);
    if (door) { spot = door; at = door; }
    // false: nothing to stand on there, so start from the middle. null: the user moved on; leave the camera alone.
    // the storey under the camera, not the roof above it (walkStartY): from fly mode inside a building too
    const y = at ? spot.y : walkStartY(from, spot.y); let aside = null;
    const ok = put ? await put() : await app.player.teleport(spot.x, spot.z, y, { outside: async () => { if (door || at && landing.stands(spot.x, y ?? null, spot.z)) return null; await landing.bring(); return aside = await landing.spot(spot.x, spot.z, y ?? null); } });
    if (ok === false) { app.toast('Nothing to stand on there'); await app.player.respawn(); }
    else if (ok && aside?.face) app.player.faceToward(aside.face.x, aside.face.z);
    else if (ok && door) app.player.faceToward(door.face.x, door.face.z);
    else if (ok && !at) faceOpen();
  }
};
app.setView = view => {
  app.state.view = view; app.player.avatar.visible = app.state.mode !== 'orbit' && view === 'third';
  app.player.refresh(); app.emit('mode', { mode: app.state.mode, view }); app.invalidate();
};

// ---- who walks in third person (viewer/avatar.js): loaded with the first walk, and kept as this device's choice ----
let figure = null, figureFails = 0; // a promise of the module's character
app.walker = walkerOf((() => { try { return localStorage.getItem('campus-walker'); } catch { return null; } })());
/** Walk as `id` from now on; without one, bring the character that is chosen. */
app.wear = async id => {
  if (id) { app.walker = walkerOf(id); try { localStorage.setItem('campus-walker', app.walker); } catch { /* private mode */ } app.emit('walker', { id: app.walker }); }
  // a file that fails is asked for again with the next walk or choice, by the same avatar: the body that is there stays its own
  figure ??= (figureFails ? import(`${import.meta.resolve('./viewer/avatar.js')}?${figureFails}`) : import('./viewer/avatar.js')).then(({ createAvatar }) => (app.player.figure = createAvatar(app, app.player.avatar))).catch(e => { figure = null; figureFails++; throw e; });
  try { await (await figure).wear(app.walker); } catch (e) { console.warn('walker:', e); }
};
// A visit that begins through the walker's own eyes gets the body after the first picture: until then the network and the graphics chip have that to do
const wearLater = () => { if (app.covered) return; app.off('drawn', wearLater); setTimeout(() => app.wear(), 1500); };
app.on('mode', ({ mode }) => { if (mode === 'orbit') return; if (app.covered && app.state.view === 'first') { app.off('drawn', wearLater); app.on('drawn', wearLater); } else app.wear(); });

// ---- the campus ----
/** Data saver is on: the places bring what the visitor needs, and the rest when asked. */
Object.defineProperty(app, 'saver', { get: () => navigator.connection?.saveData === true && !params.has('all') });
/** Load the campus tiles. `view` is a decoded permalink; its target decides which tiles come first. */
app.load = async ({ view = null, place = null } = {}) => {
  app.state.ready = app.state.complete = false;
  if (app.state.mode !== 'orbit') await app.setMode('orbit');
  if (startup.profile === 'lite') app.hold.close();
  app.look.reset(); app.home = null;
  const limit = Number(params.get('tiles')) || Infinity;
  try {
    await app.world.load({
      limit, stream: !app.saver, focus: view?.target ? { x: view.target[0], z: view.target[2] } : null,
      begin: view?.target ? null : { ...SPAWN, lens: FOV.walk },
      place, profile: startup.profile, whole: params.has('all'), // every tile, also of the squares that nobody is near
    });
  } catch (e) {
    if (e.name === 'AbortError') return;
    console.error(e); app.emit('scene:error', { error: e });
  }
};
app.on('scene:start', async ({ manifest }) => {
  app.manifest = manifest;
  app.look.setLamps(manifest.lamps); // only the site build writes them
  setLimit();
  // buildings with a real interior and their room numbers (?interiors=0 leaves the rule out, for comparison), and the
  // closed buildings; asked first, since a walk from the start view waits for it (setMode: closedDoor)
  // the page goes on without a list that does not come, and takes it when it is there
  const wanted = () => app.manifest === manifest, none = parseRooms(null); let rooms = none, places = [], begun = false;
  const show = () => {
    if (!begun) return; const was = app.rooms.volumes; app.rooms = rooms;
    app.look.setInteriors(app.interiors = [...rooms.volumes, ...(app.interiors ?? []).filter(v => !was.includes(v))]); // the small rooms that stand keep theirs
    elsewhere.nameCampus(places.filter(p => app.world.tileAt(p.x, p.z)), roomPlaces(rooms)); app.invalidate();
  };
  app.roomsReady = (params.get('interiors') === '0' ? Promise.resolve() : bringOr(async () => parseRooms(await fetchJson('./viewer/rooms.json')), got => { rooms = app.roomsLoaded = got; show(); }, { wanted }))
    .then(() => { if (wanted()) app.roomsLoaded = rooms; }); // for closedDoor before places.json lets app.rooms be set
  await bringOr(async () => (await fetchJson('./viewer/places.json')).places, got => { places = got; show(); }, { wanted });
  await app.roomsReady; if (wanted()) { begun = true; show(); }
});
app.on('campus:start', ({ base }) => {
  // a run that starts lite keeps the half-size sheets after Load everything too, as it keeps its smaller textures (world.js
  // `small`): the full sheets take about 180 MB of GPU memory
  app.look.setPaint((app.manifest.paint || []).map(p => ({ ...p, file: app.world.profile === 'lite' && p.lite || p.file })), base);
});
app.on('scene:ready', () => {
  app.state.ready = true; setLimit();
});
app.on('scene:complete', () => { app.state.complete = true; setLimit(); });
// every tile asked for (Load everything): not complete again until all of them are in
app.on('profile', () => { app.state.complete = false; });
// the soft flight limit (viewer/flight-math.js): from the manifest's tiles and skirt, the ceiling over the campus floor
function setLimit() {
  const m = app.manifest; if (!m) return;
  app.limit = flightLimit(m.tiles, { skirtHalf: m.landcover?.half ?? 2000, floorY: isFinite(app.bounds.min.y) ? app.bounds.min.y : 100 });
}
// hard stop for everything that is not eased at the limit: orbit zoom and pan, eased moves, share links
function clampView() {
  if (!app.limit) return;
  camera.position.copy(clampToLimit(camera.position, app.limit));
  if (app.state.mode === 'orbit') controls.target.copy(clampToLimit(controls.target, app.limit));
}

// the Orbit camera stays over the ground under it (pose-math.js floorPose), however it got there
const stoodEye = new THREE.Vector3(NaN), stoodAim = new THREE.Vector3(); // the pose last looked at: a still view costs nothing
for (const type of ['tile', 'tile:gone', 'level', 'ground', 'away']) app.on(type, () => stoodEye.setX(NaN)); // the ground there may be another now
const _from = new THREE.Vector3(), DOWN = new THREE.Vector3(0, -1, 0);
const AROUND = [[30, 0], [-30, 0], [0, 30], [0, -30]]; // metres: past the walls of most buildings
/**
 * The height of the ground under a point at height `y`, above `y` when the point has sunk into it; null where it is not known. Told by
 * the land's sheets (ground-math.js landIn, BUILT), so a roof, a floor or a footing is not taken for it. In a town, which has its net of land
 * heights, else the lowest surface. In a building the terrain is cut under, a surface farther over the point than a storey is a roof.
 * Where the full tiles are not in, the last detail level tells, by the lowest round the point when the point is far under it.
 */
function groundUnder(x, z, y) {
  const w = app.world; let low;
  if (app.away || w.isReady(x, z)) { // a town has its plain ground where a square is still to come
    // the sheets of land under `top`, down to the first that the point is over: nothing under that one changes the answer
    const sheets = top => {
      let found = false;
      return surfacesDown(from => {
        const h = !found && w.raycast(_from.set(x, from, z), DOWN, from + 500); if (!h) return null;
        const name = h.object.name, cat = [].concat(h.object.material)[0]?.userData.cat ?? ''; // bark is no land
        const hit = { y: h.point.y, ny: (app.away ? !TOWN_LAND.test(name) : BUILT.test(name)) ? 0 : h.normal.y, name, cat };
        found = walkable(hit) && hit.y <= y + SUNK;
        return hit;
      }, top);
    };
    let near = sheets(y + SUNK + LAYER); // what stands higher over the point is not asked for
    if (!(near.at(-1) <= y + SUNK)) near = sheets(app.bounds.max.y + 50); // sunk under all the land there
    const land = landIn(near, y);
    if (land !== null) return land;
    low = w.groundsAt(x, z).at(-1) ?? w.roughGroundAt(x, z);
    return app.away || low <= y + LAYER ? low : null;
  }
  low = w.roughGroundAt(x, z); // the highest surface of the last level, a roof as well as the land
  if (low > y + LAYER) for (const [dx, dz] of AROUND) low = Math.min(low, w.roughGroundAt(x + dx, z + dz) ?? low); // under the land only if it stands over the point all round
  return low;
}
const FLIGHT_CLEAR = 1.6, FLIGHT_NEAR = 12; // m over the land that a flight keeps, and over the highest thing below it from where the land is looked up
let stoodClear = 0;
function holdOverGround() {
  if (app.state.mode === 'fly' && !app.view.owner) {
    const eye = camera.position, clear = FLIGHT_CLEAR + app.player.ahead; if (eye.distanceToSquared(stoodEye) < 1e-6 && Math.abs(clear - stoodClear) < 1e-3) return;
    stoodClear = clear;
    const rough = app.world.roughGroundAt(eye.x, eye.z); if (rough !== null && eye.y > rough + FLIGHT_NEAR) { stoodEye.copy(eye); return; } // high up nothing is asked of the full tiles: that would build their collision
    const low = groundUnder(eye.x, eye.z, Math.max(eye.y, stoodEye.y)); // from where the last frame was: a fast dive is under the land in one
    if (low !== null && eye.y < low + clear) eye.y = low + clear;
    stoodEye.copy(eye); return;
  }
  // the film and the ride place their own camera, which looks up from low down
  if (app.state.mode !== 'orbit' || app.view.owner === 'film' || app.view.owner === 'ride') return;
  const eye = camera.position, aim = controls.target;
  if (eye.distanceToSquared(stoodEye) < 1e-6 && aim.distanceToSquared(stoodAim) < 1e-6) return;
  const next = floorPose({ position: eye, target: aim }, groundUnder);
  if (next) { eye.copy(next.position); aim.copy(next.target); camera.lookAt(aim); }
  stoodEye.copy(eye); stoodAim.copy(aim);
}

// ---- idle sway: in a storm the trees move while the view is still (look.js sway), and a flag or water near by waves in any
// weather. A slow redraw loop, 14 frames a second for the trees (8 on the lite profile), that stops 2 minutes after the last input, while the tab is hidden, and on a
// phone whose battery is low and not charging (Battery API, where there is one). Any input starts it again. ----
const lite = () => app.world.profile === 'lite';
const SWAY_IDLE_MS = 120000;
let swayUntil = performance.now() + SWAY_IDLE_MS, swayAt = 0, lowCharge = false;
let swayFrame = false; // this frame is drawn only for the sway: no forced cull, no fresh shadow map
const wake = () => { swayUntil = performance.now() + SWAY_IDLE_MS; loop.rouse(); };
for (const type of ['pointerdown', 'pointermove', 'wheel', 'keydown', 'touchstart']) addEventListener(type, wake, { passive: true });
document.addEventListener('visibilitychange', () => { if (!document.hidden) wake(); });
navigator.getBattery?.().then(b => {
  const check = () => { lowCharge = !b.charging && b.level <= 0.2; };
  check(); b.addEventListener('levelchange', check); b.addEventListener('chargingchange', check);
}).catch(() => {});
/** Seconds since the last input: what moves by itself rests after a while (viewer/weather.js). */
app.sinceInput = () => (performance.now() - swayUntil + SWAY_IDLE_MS) / 1000;
const calm = matchMedia('(prefers-reduced-motion: reduce)'); let reduced = calm.matches; calm.addEventListener('change', () => { reduced = calm.matches; }); // kept, as `tall` is
/** Whether what moves by itself rests now (viewer/pace.js atRest). A view that moves counts as input: a thumb held still on the stick, or a gamepad, sends none.
 * `saving: false`: a low battery alone does not count. */
/** Seconds since the last input or move of the camera: a stick that is held moves it without a new input. */
app.stillFor = () => Math.min(app.sinceInput(), (performance.now() - lastMove) / 1000);
app.rests = ({ saving = true } = {}) => atRest({ still: app.stillFor(), lite: lite(), reduced, battery: saving && app.batteryLow, owner: app.view.owner });
/** Whether something solid stands between two points (only with what is ready for a ray: nothing is built for it). */
const between = (from, to) => { const d = to.clone().sub(from), far = d.length() - 1; return far > 0 && !!app.world.raycast(from, d.normalize(), far, { builtOnly: true }); };
/** Pictures a second for what the wind moves in a still view: the trees in a storm, and flags (viewer/flags.js) and water (viewer/water.js) near enough to see their waves (on the lite profile for 45 s after the last input, as the clouds; never on a device that is slow to draw, nor for a tool that takes stills). */
function swayFps() {
  if (app.weather.stopped || document.hidden || app.batteryLow || performance.now() >= swayUntil) return 0;
  const { swaying, flags, water, swayUniforms: { k } } = app.look, trees = swaying ? (lite() ? 8 : 14) : 0;
  return !k.value || params.has('capture') || frameMs > SLOW_FRAME_MS || (lite() && app.sinceInput() > 45) ? trees : Math.max(trees, flags.rate(camera, tall, lite(), between), water.rate(camera, tall, lite(), between));
}
/** True while the idle sway loop runs (tests and the stats line). */
app.swayIdle = () => swayFps() > 0;

// ---- frame loop: draw only when something changed, at an even rate (viewer/pace.js) ----
const shown = new Float64Array(18), before = new Float64Array(16); // the camera of the last picture that moved, and of the run before
let moving = false, gliding = false, fov = 50, last = performance.now(), frames = 0, acc = 0, triangles = 0;
/** Whether the picture has moved since the last one. A slow drift adds up until it shows. The film's own frames all count: light and trains go on in them. */
function cameraChanged() {
  camera.updateMatrixWorld();
  const e = camera.matrixWorld.elements, p = camera.projectionMatrix.elements;
  const least = params.has('capture') || app.view.owner === 'film' ? SEEN_PX / 50 : SEEN_PX;
  if (shown[16] === p[0] && shown[17] === p[5] && !(pictureShift(shown, e, lensNow()) > least)) return false;
  shown.set(e); shown[16] = p[0]; shown[17] = p[5];
  return true;
}
/** The lens and the still picture's height for pictureShift. Things half as far as the orbit's centre count, a metre off on foot and in flight. */
function lensNow() {
  const p = camera.projectionMatrix.elements;
  return { tan: 1 / p[5], aspect: p[5] / p[0], height: canvas.height / app.look.scale, near: app.state.mode === 'orbit' ? Math.max(1, camera.position.distanceTo(controls.target) / 2) : 1 };
}
/** The orbit controls in a frame of `dt` seconds. A drag goes on as long at every frame rate, and ends when a frame would no longer show it. */
function orbit(dt) {
  before.set(camera.matrixWorld.elements);
  controls.dampingFactor = glideShare(dt); controls.update();
  controls.dampingFactor = glideShare(pace.refresh / 1000); // they update once more at each pointer event, which comes once a refresh
  if (lens === null) { const near = orbitNear(camera.position.y - controls.target.y, NEAR.orbit); if (Math.abs(near / camera.near - 1) > 0.1) { camera.near = near; camera.updateProjectionMatrix(); } }
  const turn = controls._sphericalDelta, pan = controls._panOffset; // what is left of the drag
  gliding = controls.state === -1 && !!(turn.theta || turn.phi || pan.x || pan.y || pan.z); // -1: no finger is down
  if (!gliding) return;
  camera.updateMatrixWorld();
  if (pictureShift(before, camera.matrixWorld.elements, lensNow()) < GLIDE_END * dt) { turn.set(0, 0, 0); pan.set(0, 0, 0); }
}

// While nothing is due the loop looks about 15 times a second (createTicker), because some modules look at the clock in
// `frame` (trains, clouds, lamps, the clock's sun). Not in the first AWAKE_MS after a movement or a new tile: the labels look
// for their roofs then, a few in each frame.
const AWAKE_MS = 15000, LINGER_MS = 600; // LINGER_MS: what asks for two pictures a second or more keeps it awake, or its steps would come unevenly
let arrivedAt = 0, pads = 0;
for (const type of ['tile', 'level']) app.on(type, () => { pace.arrived(); arrivedAt = performance.now(); });
app.on('mode', () => pace.retry());
app.on('scene:complete', () => pace.reset()); // frames between arriving tiles say little about the device
addEventListener('gamepadconnected', () => { pads++; loop.rouse(); });
addEventListener('gamepaddisconnected', () => { pads = Math.max(0, pads - 1); });
function idles(now) {
  if (params.has('capture') || app.covered || dirty > 0 || pace.going || app.view.owner) return false; // the film and the tour go by the clock, follow me by the phone
  if (cam.busy || app.player.moving || (pads > 0 && app.state.mode !== 'orbit')) return false; // a stick has no event
  return now - Math.max(lastMove, arrivedAt) > AWAKE_MS && performance.now() - drawnAt > LINGER_MS;
}
function run(now, woken) {
  if (drew) frameMs += (Math.min(now - last, 5000) - frameMs) * 0.3; // the frame after a draw arrives late on a slow GPU
  drew = false;
  const dt = Math.min((now - last) / 1000, woken ? pace.interval / 1000 : 0.1); last = now; // a movement starts at its first step, not at the last look
  if (lazyAt && now >= lazyAt) { dirty = Math.max(dirty, 1); lazyAt = 0; }
  const mode = app.state.mode;
  app.emit('frame', { dt, time: now });
  if (mode === 'orbit') orbit(moving ? dt : Math.min(dt, pace.interval / 1000)); else { gliding = false; app.player.step(dt, app.input.update(dt)); }
  clampView();
  holdOverGround(); if (mode === 'fly') app.player.soars(dt);
  const want = lens ?? FOV[mode];
  if (fov !== want) { fov = Math.abs(fov - want) > 0.05 ? fov + (want - fov) * (1 - Math.exp(-dt * 6)) : want; camera.fov = fov; camera.updateProjectionMatrix(); } // it ends at `want`, so that a view at rest is the same whatever its frames took (#938)
  const changed = cameraChanged();
  if (changed) { lastMove = now; app.emit('camera'); }
  // the sway clock runs with every drawn frame (the skyline's red lights pulse with it too); in a storm a slow idle
  // redraw keeps the trees of a still view moving, but not while a lazy redraw is pending: tiles streaming in on a slow
  // GPU are drawn in batches (invalidate)
  const swayDue = !changed && !(dirty > 0) && !lazyAt && now - swayAt >= 1000 / swayFps() - 2;
  if (changed || dirty > 0 || swayDue) { swayAt = now; app.look.setSway(app.weather.sway(now)); app.look.setWind(app.weather.wind(now)); }
  if (swayDue) { dirty = 1; swayFrame = true; }
  const settle = pace.view(now, changed, gliding); // a movement has ended: one sharp frame with fresh culling
  moving = changed;
  if (!app.covered && (changed || settle || dirty > 0)) {
    if (app.instead) app.instead();
    else {
      app.look.update(mode === 'orbit' ? controls.target : null, settle || (dirty > 0 && !swayFrame));
      triangles = counted(renderer.info, () => app.look.render(pace.scale));
    }
    swayFrame = false;
    if (dirty > 0) dirty--;
    drew = true; drawnAt = performance.now(); lazyAt = 0; // this draw shows whatever a lazy request was waiting for
    pace.drew(); frames++; app.emit('drawn');
  }
  acc += dt;
  if (acc >= 1) { app.emit('stats', { fps: Math.round(frames / acc), triangles, scale: app.look.scale }); frames = 0; acc = 0; }
}

// ---- start ----
app.out = createOut();
const ui = createUI(app);
app.tools = ui.tools;
startTips();
createPhone(app);
const offline = startOffline(app, params);
app.props = createProps(app);
const elsewhere = createAway(app, { trees: scenery.trees, props: app.props });
app.follow = createFollow(app);
app.route = createRoute(app, { picked: ui.shut });
const landing = app.landing = createLanding(app);
app.nav = createNav(app);
app.sound = createSound(app);
// what comes after the campus: finds, small rooms, cards, trains, the ride (viewer/areas.js)
const areas = createAreas(app, params), offAreas = app.on('scene:ready', () => { offAreas(); areas.all(); });
/** The small rooms, after the campus, or sooner for a trip. */
app.bringSmallRooms = () => areas.begin('smallRooms');
/** Bloomfield, with the university's campus there (viewer/bloomfield.js); its code comes with the first visit. */
let town = null, townFails = 0;
const townCode = () => (town ??= (townFails ? import(`${import.meta.resolve('./viewer/bloomfield.js')}?${townFails}`) : import('./viewer/bloomfield.js')).catch(e => { townFails++; throw e; }).then(m => m.createBloomfield(app, { away: elsewhere })));
/** Someone is about to go there: its code and the list of its files come (50 KB), no models. */
app.expectBloomfield = () => townCode().then(t => t.know().catch(() => {}), () => { town = null; }); // what fails is asked for again by the trip
/** Resolves to false when its code did not come: asked for again the next time. */
app.toBloomfield = how => travel(async () => {
  let there; try { there = await townCode(); } catch (e) { console.warn(e); town = null; app.world.rest(false); app.toast('Bloomfield did not load. Try again.'); return false; }
  await there.go(how); return true;
});
app.toMontclair = (stop, stand, at) => travel(async () => { if (app.away === 'bloomfield') await (await town).leave(stop, stand, at); return true; });
/** One trip between the places at a time; `app.travelling` while it runs, event 'travel' when it is over. */
let trip = Promise.resolve();
function travel(go) {
  if (app.travelling) return Promise.resolve(true);
  app.travelling = true; trip = go().finally(() => { app.travelling = false; app.emit('travel'); }); return trip;
}
app.setQuality(startup.quality);
app.live ? app.followTime() : app.resetTime();
resize();
loop.start();
offline.catch(e => console.warn(e)); ui.start();

// test hook for headless screenshots and the smoke test
window.__campus = {
  app, THREE, camera, controls, pace,
  get loaded() { return app.state.complete; }, get ready() { return app.state.ready; },
  goto(x, y, z, tx, ty, tz) { if (app.state.mode !== 'orbit') app.setMode('orbit'); cam.cancel(); camera.position.set(x, y, z); controls.target.set(tx, ty, tz); controls.update(); app.invalidate(); },
  groundAt: (x, z) => app.world.groundAt(x, z),
  get tools() { return ui.tools; }, get ride() { return app.ride; },
  trees: scenery.trees, sky: nightSky, get levels() { return app.world.levels; }, get grass() { return scenery.grass; },
};
