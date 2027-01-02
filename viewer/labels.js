// Place-name labels drawn over the 3D view. Each label is a button in #overlay anchored 6 m above
// the top of the model at its place (of its last detail level where the tiles are not in, within 1 m); clicking it flies there. Room numbers (viewer/rooms.json) sit at
// a fixed height above their floor and show only near, on the camera's floor, in walk mode or inside.
// Layout runs only when the camera moved, writes transforms only, and never reads layout in the frame path (sizes are measured once per label).
import * as THREE from 'three';
import { labelPriority, distanceOpacity, inRange, labelReach, declutter, heldIn, labelText } from './labels-math.js';
import { visibleRooms, roomHere, sightPass, sightPending, volumeAt } from './rooms-math.js';

const STORE = 'campus-labels';
const ABOVE = 6;            // metres above the top of the model
const PARKING = 200;        // lots only show within this, half as far in flight, never on foot (a walker reads the signs)
const SMALL_R = 15, SMALL = 250; // places (not stations) under SMALL_R m in footprint radius only show within SMALL m
const NEAR_MOVING = 12;     // in walk and fly, hide labels nearer than this
const HERE = 30;            // metres from a place's footprint that a walker is at it
const TRIES_PER_FRAME = 3;  // ground lookups per frame while anchors are missing
const RETRY_MS = 1500;      // wait before asking again for a place that missed
const CONFIRM_MS = 4000;    // wait between confirming lookups for a place that hit
const CONFIRMS = 3;         // hits needed before a place stops being asked
const GROUP = 30;           // labels that come into the page at a time
const HIGHLIGHT_MS = 6000;
const ROOM_ABOVE = 2.1;      // room numbers: metres above their floor, about a door head
const BLOCKERS = '#top, #menu:not([hidden]), #menu-call, .hud-map, .out'; // what stands over the view (.out holds the directions); the shut menu keeps its box

/**
 * Create the place labels.
 * @param app the shared app object (see docs/VIEWER.md)
 * @returns {{ setVisible(on: boolean): void, readonly visible: boolean, highlight(place: object|null): void, dispose(): void }}
 */
export function createLabels(app) {
  const { camera } = app;
  const host = document.getElementById('overlay') || document.body;
  const layer = document.createElement('div');
  layer.className = 'lbl-layer';
  host.appendChild(layer);

  let labels = [];          // { place, el, w, h, anchor: Vector3, hit, checks, found, nextTry, shown, key, opacity }
  let visible = readStored();
  let highlighted = null;   // place object
  let highlightTimer = 0;
  let dirty = true;         // relayout on the next frame even if the camera did not move
  let blocked = [];         // interface boxes labels must not sit under
  let width = innerWidth, height = innerHeight;
  const v = new THREE.Vector3();
  layer.hidden = !visible;

  function readStored() {
    try { return localStorage.getItem(STORE) !== 'off'; } catch { return true; }
  }

  function build() {
    for (const l of labels) l.el.remove();
    const rooms = app.roomPlaces || [];
    labels = (app.places || []).concat(rooms).filter(p => p && Number.isFinite(p.x) && Number.isFinite(p.z) && p.name).map(place => {
      const room = place.kind === 'room';
      const el = document.createElement('button');
      el.type = 'button';
      el.className = `lbl lbl-${place.kind || 'place'}`;
      const text = document.createElement('span');
      text.className = 'lbl-text';
      text.textContent = room ? place.number : labelText(place.name); // the number alone: the building is around you
      if (!room && text.textContent !== place.name) { el.setAttribute('aria-label', `${text.textContent}, ${place.name}`); el.title = place.name; }
      const stem = document.createElement('span');
      stem.className = 'lbl-stem';
      stem.setAttribute('aria-hidden', 'true');
      el.append(text, stem);
      el.addEventListener('click', () => { if (!room && text.textContent !== place.name) app.toast(place.name); app.pickPlace(place); });
      // a room's anchor is given (its floor plus ROOM_ABOVE): no ground lookup
      const anchor = new THREE.Vector3(place.x, room ? place.y + ROOM_ABOVE : app.land + ABOVE, place.z);
      return { place, el, w: 0, h: 0, anchor, room: room ? rooms.indexOf(place) : -1, hit: false, checks: CONFIRMS, found: room, nextTry: 0, shown: false, key: '', opacity: -1 };
    });
    lay(labels);
  }
  /** They come into the page some at a time, a picture between: hundreds at once are a long layout on a phone. */
  async function lay(all) {
    for (let i = 0; i < all.length; i += GROUP) await app.world.inTurn(() => { if (all !== labels) return; layer.append(...all.slice(i, i + GROUP).map(l => l.el)); measure(); dirty = true; app.invalidate(); });
  }

  // One layout read for all labels, here and never per frame (they start hidden but laid out).
  // While the layer is switched off nothing has a size, so this runs again when it is switched on.
  // Screen boxes of the search, the menu and what is out, so labels do not hide half under them. Read on resize,
  // clicks (the menu opens and closes), mode changes and when a thing comes out or goes, never per frame.
  function readBlocked() {
    blocked = [];
    for (const el of document.querySelectorAll(BLOCKERS)) {
      const r = el.getBoundingClientRect();
      if (r.width && r.height) blocked.push({ x: r.left, y: r.top, w: r.width, h: r.height });
    }
    dirty = true;
  }

  function measure(all = false) {
    if (!visible) return;
    for (const l of labels) if (l.el.parentNode && (all || !l.w)) { l.w = l.el.offsetWidth; l.h = l.el.offsetHeight; }
  }

  // Top of the model at a place. builtOnly never stalls a frame; it returns null until the tile's
  // collision is ready, so places that miss are asked again later. Collision for a tile is built mesh
  // by mesh, so the first hit can be the terrain under a roof whose mesh is not ready yet: a hit is
  // confirmed a few times, seconds apart, keeping the highest, before the place stops being asked.
  function pump(now) {
    let budget = TRIES_PER_FRAME;
    for (const l of labels) {
      if (budget <= 0) break;
      if (l.found || now < l.nextTry) continue;
      budget--;
      const y = app.world.groundAt(l.place.x, l.place.z, null, { builtOnly: true });
      if (y != null && Number.isFinite(y)) {
        if (!l.hit || y + ABOVE > l.anchor.y + 0.01) { l.anchor.y = y + ABOVE; dirty = true; }
        l.hit = true;
        if (--l.checks <= 0) l.found = true; else l.nextTry = now + CONFIRM_MS;
      } else {
        l.nextTry = now + RETRY_MS;
        l.rough ??= app.world.roughGroundAt(l.place.x, l.place.z); // far off: the level that stands there
        const fallback = (l.rough ?? l.place.floor ?? app.land) + ABOVE;
        if (!l.hit && l.anchor.y !== fallback) { l.anchor.y = fallback; dirty = true; }
      }
    }
  }

  function hide(l) {
    if (!l.shown) return;
    l.shown = false; l.el.classList.remove('lbl-shown');
  }

  // Room labels by line of sight: of the rooms near enough on this floor (visibleRooms), show those whose label
  // point a ray from the camera reaches without hitting a wall, and always the room the camera stands in.
  // At most SIGHT_RAYS rays a pass, only when the camera moved, on collision already built (never stalls).
  const SIGHT_RAYS = 12, sightMemo = new Map(), sightAt = new THREE.Vector3(Infinity, 0, 0), _sd = new THREE.Vector3();
  let sightShown = new Set(), sightFrom = 0; // sightFrom: the pass at which the camera last moved
  function roomsInSight() {
    const ids = visibleRooms(app.rooms, camera.position, app.state.mode);
    const here = roomHere(app.rooms, camera.position);
    if (camera.position.distanceToSquared(sightAt) >= 1e-6) { sightAt.copy(camera.position); sightFrom = (sightMemo.pass ?? 0) + 1; }
    else if (!sightPending(ids, sightMemo, sightFrom, here)) { // all checked from here
      // the mode can change with the camera still (walk to fly): rooms that may no longer show leave the kept set
      for (const id of sightShown) if (!ids.includes(id)) sightShown.delete(id);
      return sightShown;
    }
    const cast = id => {
      const r = app.rooms.rooms[id];
      _sd.set(r.x, r.y + ROOM_ABOVE, r.z).sub(camera.position);
      const d = _sd.length(); if (d < 0.5) return true;
      return !app.world.raycast(camera.position, _sd.divideScalar(d), d - 0.3, { builtOnly: true });
    };
    sightShown = sightPass(ids, sightMemo, cast, { budget: SIGHT_RAYS, here });
    // a room checked earlier but out of reach now must not come back from the memo
    for (const id of sightShown) if (!ids.includes(id)) sightShown.delete(id);
    if (sightPending(ids, sightMemo, sightFrom, here)) dirty = true; // more rays on the next frame
    return sightShown;
  }

  // On foot, a place name whose building stands behind something nearer (another building, a wall) is hidden: a ray from
  // the eye to its label point that stops short of the place's own footprint. At most PLACE_RAYS rays a pass, on
  // collision already built; a label is checked again once the walker has moved PLACE_MOVE m, or after PLACE_RECHECK ms
  // (collision near the walker may have been built since, the label point moved, or a small step cleared the edge of
  // what was in the way).
  const PLACE_RAYS = 8, PLACE_MOVE = 4, PLACE_RECHECK = 1500, placeSight = new Map();
  let placeRays = 0, recheckAt = Infinity;
  function behind(l) {
    const p = camera.position, now = performance.now();
    let s = placeSight.get(l);
    // the same eye (a jump changes only its height) and the same label point (it rises once its roof is found)
    const same = s && Math.abs(s.x - p.x) + Math.abs(s.z - p.z) < PLACE_MOVE && Math.abs(s.y - p.y) < 0.5 && s.ay === l.anchor.y;
    if (same && now < s.t + PLACE_RECHECK) {
      recheckAt = Math.min(recheckAt, s.t + PLACE_RECHECK);
      return s.hidden;
    }
    if (placeRays >= PLACE_RAYS) { dirty = true; return s ? s.hidden : true; } // not checked yet: hidden until it is
    placeRays++;
    _sd.copy(l.anchor).sub(p);
    const d = _sd.length(), hit = app.world.raycast(p, _sd.divideScalar(d), d, { builtOnly: true });
    s = { x: p.x, y: p.y, z: p.z, ay: l.anchor.y, t: now, hidden: !!hit && hit.distance < d - (l.place.r ?? 0) - 5 };
    placeSight.set(l, s);
    recheckAt = Math.min(recheckAt, now + PLACE_RECHECK);
    return s.hidden;
  }

  function layout() {
    dirty = false; placeRays = 0; recheckAt = Infinity;
    const onFoot = app.state.mode === 'walk';
    if (!visible || !labels.length) return;
    const moving = app.state.mode !== 'orbit';
    const { far, fadeFrom } = labelReach(app.state.mode, app.state.mode === 'orbit' ? camera.position.distanceTo(app.controls.target) : 0); // walk (eye level) reaches less far than the air
    const items = [], owners = [];
    const rooms = app.rooms?.rooms.length ? roomsInSight() : null;
    // inside a building with rooms, place names (seen through its walls and roof) give way to room numbers
    const indoors = !!app.rooms?.volumes.length && volumeAt(app.rooms.volumes, camera.position) >= 0;
    // outside, few place names, well apart: the ones a visitor needs, not every footprint; inside, the room numbers
    const max = indoors ? (width < 700 ? 12 : 28) : width < 700 ? 6 : 14;
    for (const l of labels) {
      if (!l.el.parentNode) continue;
      const isOn = l.place === highlighted;
      const dist = camera.position.distanceTo(l.anchor);
      const ok = l.room >= 0 ? !!rooms?.has(l.room)
        : isOn ? onFoot || !(moving && dist < NEAR_MOVING) : !indoors && inRange(l.place.kind, dist, { far: (l.place.r ?? 0) < SMALL_R && l.place.kind !== 'station' ? Math.min(far, SMALL) : far, parking: app.state.mode === 'walk' ? 0 : moving ? PARKING / 2 : PARKING, minimum: moving ? NEAR_MOVING : 0 });
      if (!ok) { hide(l); continue; }
      // camera space first: anything at or behind the camera plane has no sensible projection
      v.copy(l.anchor).applyMatrix4(camera.matrixWorldInverse);
      // on foot at the place just picked its name stays in the view: before the door the roof is over the top of it, and the middle of the building often beside it
      const here = isOn && onFoot && l.room < 0 && Math.hypot(l.anchor.x - camera.position.x, l.anchor.z - camera.position.z) < (l.place.r ?? 0) + HERE, ahead = v.z <= -camera.near;
      if (!ahead && !here) { hide(l); continue; }
      v.applyMatrix4(camera.projectionMatrix);
      const sx = ahead ? (v.x + 1) / 2 * width : width / 2, down = (1 - v.y) / 2 * height, sy = here && (!ahead || down > height) ? 0 : down; // a held name stands at the top, also while its point is still on the ground
      // anchor is the bottom centre of the label (the dot at the foot of the stem)
      let x = sx - l.w / 2, y = sy - l.h; const own = y;
      if (here) ({ x, y } = heldIn({ x, y, w: l.w, h: l.h }, { width, height, blocked }));
      l.el.classList.toggle('lbl-held', y !== own || x !== sx - l.w / 2);
      // only whole labels: one cut by the screen edge reads as a different name
      if (x < 0 || x + l.w > width || y < 0 || y + l.h > height) { hide(l); continue; }
      if (onFoot && !isOn && l.room < 0 && behind(l)) { hide(l); continue; }
      // near room numbers come before place names: inside a building they are what you look for
      const priority = l.room >= 0 ? 1000 - dist : labelPriority(l.place.kind, l.place.r, dist);
      items.push({ x, y, w: l.w, h: l.h, priority, forced: isOn && l.room < 0, dist });
      owners.push(l);
    }
    const keep = new Set(declutter(items, { max, pad: width < 700 ? 8 : 14, blocked }));
    for (let i = 0; i < items.length; i++) {
      const l = owners[i], it = items[i];
      if (!keep.has(i)) { hide(l); continue; }
      // the percentages put the label's bottom centre on the anchor whatever its real size, so a
      // stale measurement can only affect decluttering, never where the dot lands
      const key = `translate3d(${(it.x + it.w / 2).toFixed(1)}px,${(it.y + it.h).toFixed(1)}px,0) translate(-50%,-100%)`;
      if (key !== l.key) { l.key = key; l.el.style.transform = key; }
      const op = it.forced ? 1 : Math.round(distanceOpacity(it.dist, fadeFrom, far) * 20) / 20;
      if (op !== l.opacity) { l.opacity = op; l.el.style.opacity = String(op); }
      if (!l.shown) { l.shown = true; l.el.classList.add('lbl-shown'); }
    }
  }

  /** `keep`: the visitor's own choice, for the next visit too; what a link asks for is not. */
  function setVisible(on, { keep = true } = {}) {
    on = !!on;
    if (on === visible) return;
    visible = on; layer.hidden = !on;
    measure();
    if (!on) for (const l of labels) hide(l);
    if (keep) try { localStorage.setItem(STORE, on ? 'on' : 'off'); } catch { /* private mode */ }
    dirty = true;
    app.emit('labels', { on });
  }

  function highlight(place) {
    clearTimeout(highlightTimer);
    // match by identity, falling back to the OSM id so a copy of a place still finds its label
    const l = place && labels.find(x => x.place === place || (place.osm && x.place.osm === place.osm && x.place.name === place.name));
    highlighted = l ? l.place : place || null;
    for (const x of labels) x.el.classList.toggle('lbl-on', x.place === highlighted);
    dirty = true;
  }

  /** A place was picked, or the walker stands before it now: its name is the red one from then on for 6 s. */
  function picked({ place }) {
    highlight(place);
    highlightTimer = setTimeout(() => { if (highlighted === place || highlighted?.osm === place?.osm) highlight(null); }, HIGHLIGHT_MS);
  }

  const offs = [
    app.on('places', build),
    app.on('tile', () => { for (const l of labels) if (!l.found) l.nextTry = 0; }),
    // the camera event comes after the controls update and before drawing, so labels match this frame
    app.on('camera', () => layout()),
    // the label font size changes at the phone breakpoint, so sizes are read again on resize
    app.on('resize', ({ width: w, height: h }) => { width = w; height = h; measure(true); readBlocked(); }),
    app.on('mode', () => setTimeout(readBlocked)),
    app.on('route', () => setTimeout(readBlocked)), // the route card and navigation card open and close
    app.on('place', picked), app.on('before', picked),
    app.on('frame', ({ time }) => {
      if (visible && labels.length) pump(time ?? performance.now());
      if (dirty || performance.now() >= recheckAt) layout();
    }),
  ];
  if (app.places?.length) build();
  // after the click's or key's handlers have opened or closed the menu
  const onClick = () => setTimeout(readBlocked, 50);
  addEventListener('click', onClick, true);
  addEventListener('keyup', onClick, true);
  const outs = new ResizeObserver(() => { readBlocked(); layout(); }); for (const el of document.querySelectorAll('.out, .hud-map')) outs.observe(el);
  readBlocked();
  document.fonts?.ready.then(() => { measure(true); dirty = true; });

  return {
    setVisible,
    get visible() { return visible; },
    highlight,
    dispose() {
      clearTimeout(highlightTimer); outs.disconnect();
      for (const off of offs) off();
      removeEventListener('click', onClick, true);
      removeEventListener('keyup', onClick, true);
      layer.remove(); labels = [];
    },
  };
}
