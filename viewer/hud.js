// Heads-up display over the 3D view: compass, scale bar and a top-down minimap, and the position readout in the
// info panel (#info-position).
// DOM only, except the minimap picture, which is the model itself drawn once from above
// (map-picture.js) and kept as a static image until a tile comes in that it does not show.
import * as THREE from 'three';
import { CAMPUS, compassPoint, convergenceDeg, formatLatLon, localToLatLon } from './geo.js';
import {
  metresPerPixel, niceScale, formatScale, formatElevation, mapExtent, mapToWorld,
  northOffset, northYaw, horizontalFov, headingLabel, heldBy, addsToMap, mapGap, mapSpan, centredExtent,
} from './hud-math.js';
import { standY, outsideRoof, isDeck } from './rooms-math.js';
import { createMapPicture } from './map-picture.js';
import { drawnSpan } from './map-math.js';
import { createDrawnMap, drawRoom, STYLES } from './map-draw.js';

const DRAW_MS = 50;            // the minimap redraws at most 20 times a second while the view moves
const READOUT_MS = 200;        // position and scale update at most 5 times a second
const NEAR_M = 400;            // the close picture round the focus, in metres: a walk's 220 m map at 1.3 to 2.6 px a metre
const NEAR_SPAN = 280;          // the map uses and refreshes the close picture when it shows this many metres or fewer
const NEAR_MOVE = 50;          // redraw the close picture once the focus is this far from its middle
const PHOTO = { walk: 160, least: 220, most: 420 }; // metres across the picture of `?map=photo`, on a map of 200 pixels: never so many that a house is a speck
const KEY_STEP = 20;           // metres per arrow key press on the map
const PAPER = [233, 236, 239]; // map background where the model has nothing
const PAPER_CSS = `rgb(${PAPER.join(',')})`;
const STORE = 'campus-map';
// The buildings with a room to go in, until their list is on main (viewer/smallrooms.json): the outline of the plan of Bloomfield, and where the light stands.
const ROOMS = { bloomfield: [{ ring: [[518.83, 6469.89], [519.71, 6472.57], [505.85, 6477.14], [511.61, 6494.46], [531.98, 6487.75], [525.33, 6467.74]], light: [518.9, 6483.5] }] };
const CONV = convergenceDeg(CAMPUS.lat, CAMPUS.lon);
const SVG = 'http://www.w3.org/2000/svg';

function el(tag, cls, attrs = {}) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  return e;
}
function svg(tag, attrs = {}) {
  const e = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  return e;
}
function load() {
  try { return localStorage.getItem(STORE); } catch { return null; }
}
function save(on) {
  try { localStorage.setItem(STORE, on ? '1' : '0'); } catch { /* private mode */ }
}

/**
 * Build the HUD inside #overlay. Returns { setMap(on), map, setVisible(on), dispose() }.
 * Emits `hud:map` { on } whenever the minimap is shown or hidden.
 */
export function createHud(app) {
  const { camera, controls } = app;
  const overlay = document.getElementById('overlay');
  // the whole campus from above: about 2 m a pixel, 4 on the lite profile, where graphics memory is short
  const MAP_PX = app.world.profile === 'lite' ? 512 : 1024;

  // ---- DOM ----
  const root = el('div', 'hud');
  const left = el('div', 'hud-left');
  const compass = el('button', 'hud-compass', { type: 'button', 'aria-label': 'Face north', title: 'Face north' });
  const dial = el('span', 'hud-dial', { 'aria-hidden': 'true' });
  dial.innerHTML = '<svg viewBox="-20 -20 40 40" focusable="false"><circle r="18.5" class="hud-dial-ring"/>'
    + '<path d="M0 -18 L4 -11 L-4 -11 Z" class="hud-dial-n"/><path d="M0 17.5 L2.5 13 L-2.5 13 Z" class="hud-dial-s"/>'
    + '<path d="M17.5 0 L13 0 M-17.5 0 L-13 0" class="hud-dial-tick"/>'
    + '<text y="1" class="hud-dial-label">N</text></svg>';
  const bearing = el('span', 'hud-bearing', { 'aria-hidden': 'true' });
  compass.append(dial, bearing);

  const map = el('div', 'hud-map');
  const view = el('div', 'hud-map-view', { role: 'application', tabindex: '0', 'aria-label': 'Campus map. Click to move the view.' });
  // the whole campus from above (offscreen); the map shows the part around the focus, with the paths over it
  const pic = el('canvas', '', { width: MAP_PX, height: MAP_PX });
  // the same at close range round the focus, so buildings and paths stay sharp on a walk (the whole-campus picture
  // is about 2 m a pixel, blurry blocks at a walk's zoom)
  const nearPic = el('canvas', '', { width: MAP_PX, height: MAP_PX });
  const screen = el('canvas', 'hud-map-pic', { 'aria-hidden': 'true' });
  // you are always in the middle: an arrow for your heading and a faint wedge for what the view shows
  const marks = svg('svg', { class: 'hud-map-marks', viewBox: '-50 -50 100 100', 'aria-hidden': 'true' });
  const turn = svg('g');
  const wedge = svg('path', { class: 'hud-wedge' });
  const arrow = svg('path', { class: 'hud-arrow', d: 'M0 -7.5 L5.6 6 L0 3.2 L-5.6 6 Z' });
  turn.append(wedge, arrow); marks.append(turn);
  view.append(screen, marks);
  const close = el('button', 'hud-map-close', { type: 'button', 'aria-label': 'Hide map', title: 'Hide map' });
  close.textContent = '×';
  map.append(view, close);
  left.append(compass, map);

  const info = el('div', 'hud-info');
  const scale = el('div', 'hud-scale', { 'aria-hidden': 'true' });
  const bar = el('span', 'hud-scale-bar');
  const scaleText = el('span', 'hud-scale-label');
  scale.append(bar, scaleText);
  const readout = el('div', 'hud-readout');
  const where = el('span', 'hud-where');
  const latlon = el('span', 'hud-latlon');
  const elev = el('span', 'hud-elev');
  readout.append(where, latlon, elev);
  info.append(scale);
  document.getElementById('info-position').append(readout);
  root.append(left, info);
  overlay.append(root);

  // ---- state ----
  const stored = load();
  let mapOn = stored === '1' ? true : stored === '0' ? false : innerWidth >= 900;
  map.hidden = !mapOn;
  let canvasH = app.canvas.clientHeight || innerHeight, aspect = camera.aspect;
  let pending = true, lastReadout = -Infinity;
  const shown = { dial: NaN, bearing: '', where: null, latlon: '', elev: '', scaleOn: null, metres: -1, px: -1, u: NaN, v: NaN, g: NaN, fov: NaN };
  const _f = new THREE.Vector3(), _d = new THREE.Vector3();

  // ---- the map's style, to choose from: today's picture, `photo` (the same, sharp and with a limit) or one of STYLES ----
  let style = new URLSearchParams(location.search).get('map'), drawn = null, asked = false, drawnView = null, streetName = '';
  const isDrawn = () => style in STYLES;
  const night = () => (app.sun?.elevation ?? 90) < -3;
  function setStyle(name) {
    style = name in STYLES || name === 'photo' ? name : null;
    map.classList.toggle('round', !!STYLES[style]?.round); map.dataset.map = style ?? 'today';
    if (isDrawn() && !asked) { asked = true; fetch('./viewer/map.json').then(r => r.json()).then(j => { drawn = createDrawnMap(j); drawDue = true; if (mapOn) drawMap(); }).catch(() => { asked = false; }); }
    near = null; shown.g = NaN; updateMarks(); drawDue = true; if (!isDrawn()) schedule(0);
  }
  /** Metres from the eye to what it looks at, or to the ground under it in the air. */
  function eyeAway() {
    if (app.state.mode === 'orbit') return camera.position.distanceTo(controls.target);
    const g = app.world.groundAt(camera.position.x, camera.position.z, null, { builtOnly: true }) ?? app.world.roughGroundAt(camera.position.x, camera.position.z) ?? 100;
    return Math.max(0, camera.position.y - g) * 2;
  }
  /** Metres across the picture that the map shows. */
  const pictureSpan = () => (style === 'photo' ? drawnSpan(app.state.mode, eyeAway(), PHOTO) * (view.clientWidth || 200) / 200 : mapSpan(app.state.mode, camera.position.distanceTo(controls.target)));
  const nearSize = () => (style === 'photo' ? pictureSpan() * 1.5 : NEAR_M);

  // ---- compass ----
  function updateCompass() {
    const h = app.heading();
    const r = Math.round(h * 2) / 2;
    if (r !== shown.dial) { shown.dial = r; dial.style.transform = `rotate(${-r}deg)`; }
    const text = headingLabel(h, compassPoint(h));
    if (text !== shown.bearing) { shown.bearing = text; bearing.textContent = text; }
    return h;
  }
  function faceNorth() {
    if (app.state.mode === 'orbit') {
      const t = controls.target, off = _d.copy(camera.position).sub(t);
      const { dx, dz } = northOffset(Math.max(Math.hypot(off.x, off.z), 0.01), CONV);
      app.flyTo({ position: new THREE.Vector3(t.x + dx, t.y + off.y, t.z + dz), target: t.clone() }, { duration: 0.8, lift: 0 });
    } else {
      app.player.yaw = northYaw(CONV);
      app.player.refresh(); app.invalidate();
    }
  }
  // walk mode on a phone (style.css, "Walk mode on a phone"): the compass alone stays up, and while the minimap is on
  // a tap on the compass shows or hides it instead of turning north (follow me turns the view with the phone)
  const phone = matchMedia('(max-width:700px)');
  const folded = () => phone.matches && app.state.mode === 'walk' && mapOn;
  function syncCompass() {
    const f = folded();
    if (!f) root.classList.remove('open'); // out of walk mode on a phone the minimap is always up: a later walk starts folded
    const open = root.classList.contains('open');
    const label = f ? (open ? 'Hide map' : 'Show map') : 'Face north';
    compass.setAttribute('aria-label', label); compass.title = label;
    if (f) compass.setAttribute('aria-expanded', String(open)); else compass.removeAttribute('aria-expanded');
  }
  compass.addEventListener('click', () => { if (folded()) { root.classList.toggle('open'); syncCompass(); fitScreen(); drawDue = true; } else faceNorth(); });
  phone.addEventListener('change', syncCompass);
  app.on('mode', syncCompass);
  syncCompass();

  // ---- scale bar and position readout ----
  function setText(node, key, text) {
    if (shown[key] !== text) { shown[key] = text; node.textContent = text; }
  }
  function updateScale() {
    const on = app.state.mode === 'orbit';
    if (on !== shown.scaleOn) { shown.scaleOn = on; scale.hidden = !on; }
    if (!on) return;
    const mpp = metresPerPixel(camera.position.distanceTo(controls.target), camera.fov, canvasH);
    const { metres, px } = niceScale(mpp);
    const w = Math.round(px);
    if (w !== shown.px) { shown.px = w; bar.style.width = `${w}px`; }
    if (metres !== shown.metres) { shown.metres = metres; scaleText.textContent = formatScale(metres); }
  }
  function updateReadout() {
    const mode = app.state.mode;
    let y = null, rough = false;
    if (mode === 'orbit') {
      _f.copy(controls.target);
      y = app.world.groundAt(_f.x, _f.z, null, { builtOnly: true }); // builtOnly: never stall a frame
      if (y === null) { y = app.world.roughGroundAt(_f.x, _f.z); rough = true; } // the eye is far from it
    } else {
      _f.copy(mode === 'walk' && app.player.placed ? app.player.position : camera.position);
      y = _f.y;
    }
    const { lat, lon } = localToLatLon(_f.x, _f.z);
    setText(where, 'where', mode === 'fly' ? 'Camera' : '');
    setText(latlon, 'latlon', formatLatLon(lat, lon));
    setText(elev, 'elev', y === null ? '' : formatElevation(y, rough));
  }

  // ---- minimap picture ----
  let ext = null, stale = true, timer = 0, lastMap = -Infinity, rush = false;
  let mapCost = 0; // milliseconds from asking for the last map picture to its pixels: it draws the whole campus
  let nearCost = 0; // the same for the close picture, which draws far less
  const picture = createMapPicture(app, MAP_PX, PAPER);
  let busy = false, gone = false; // a picture is on its way from the graphics card; the HUD was taken down
  const ctx = pic.getContext('2d'), nctx = nearPic.getContext('2d'), sctx = screen.getContext('2d');
  let near = null, nearStale = true; // the close picture's extent; a tile came in since that it does not show
  let held = heldBy([]), nearHeld = held, nearFor = null; // what each picture shows of every tile; where the close one was asked for
  let shownExt = null, drawDue = true, lastDraw = -Infinity, walks = null, streets = null;
  // the walking paths and streets from OpenStreetMap (viewer/paths.json), in world metres
  fetch('./viewer/paths.json').then(r => r.json()).then(j => {
    const n = j.nodes, street = j.flags?.street ?? 4;
    walks = new Path2D(); streets = new Path2D();
    for (const [a, b, flags] of j.edges) {
      const p = flags & street ? streets : walks;
      p.moveTo(n[2 * a], n[2 * a + 1]); p.lineTo(n[2 * b], n[2 * b + 1]);
    }
    drawDue = true;
  }).catch(() => { /* the map shows without its paths */ });
  function fitScreen() {
    const dpr = Math.min(2, devicePixelRatio || 1), w = Math.round(view.clientWidth * dpr), h = Math.round(view.clientHeight * dpr);
    if (w && (screen.width !== w || screen.height !== h)) { screen.width = w; screen.height = h; drawDue = true; }
  }
  new ResizeObserver(fitScreen).observe(view);

  /** Draw the campus from straight above into the picture. Resolves to false if there is nothing to draw. */
  async function renderMap() {
    const b = app.bounds;
    if (b.isEmpty() || !isFinite(b.min.x) || !isFinite(b.max.y)) return false;
    const e = mapExtent(b.min.x, b.min.z, b.max.x, b.max.z);
    stale = false; held = heldBy(app.world.tiles); // now: what comes in while the pixels are on their way counts again
    mapCost = await render(e, ctx);
    ext = e;
    return true;
  }
  /** The close picture, centred on the focus. */
  async function renderNear() {
    if (app.bounds.isEmpty() || !isFinite(app.bounds.max.y)) return false;
    app.focus(_f);
    const e = nearFor = centredExtent(_f.x, _f.z, nearSize());
    nearStale = false; nearHeld = heldBy(app.world.tiles);
    nearCost = await render(e, nctx);
    near = e;
    return true;
  }
  /**
   * Whether the map's zoom wants the close picture: 'moved' when it is missing or off-centre (the map would show the
   * blurry picture), 'stale' when tiles changed under it, else false.
   */
  function nearDue() {
    if (style !== 'photo' && pictureSpan() > NEAR_SPAN) return false; // walking, and orbit close in
    if (!near) return 'moved';
    app.focus(_f);
    if (Math.max(Math.abs(_f.x - near.x0 - near.size / 2), Math.abs(_f.z - near.z0 - near.size / 2)) > near.size * NEAR_MOVE / NEAR_M) return 'moved';
    if (style === 'photo' && Math.abs(Math.log(near.size / nearSize())) > 0.25) return 'moved';
    return nearStale ? 'stale' : false;
  }
  /** Resolves to the milliseconds it took. Nothing waits for the graphics card: the pixels come some frames later. */
  async function render(e, into) {
    const b = app.bounds, half = e.size / 2;
    const cx = e.x0 + half, cz = e.z0 + half, top = b.max.y + 100;
    const began = performance.now();
    const cam = new THREE.OrthographicCamera(-half, half, half, -half, 1, top - b.min.y + 200);
    cam.up.set(0, 0, -1); // north (-Z) at the top of the picture, east to the right
    cam.position.set(cx, top, cz); cam.lookAt(cx, b.min.y, cz);
    cam.updateMatrixWorld(); cam.updateProjectionMatrix();
    into.putImageData(new ImageData(await picture.take(cam), MAP_PX, MAP_PX), 0, 0);
    lastMap = performance.now();
    return lastMap - began;
  }
  let timerAt = 0;
  /** Try for a picture in `delay` ms, or sooner if one is already due later (a close picture must not wait out the
   * long gap of the whole-campus one). */
  function schedule(delay) {
    const at = performance.now() + delay;
    if (timer && timerAt <= at) return;
    clearTimeout(timer);
    timer = setTimeout(tryMap, delay); timerAt = at;
  }
  async function tryMap() {
    timer = 0;
    const due = mapOn && nearDue();
    if (isDrawn()) return; // no picture of the model is needed
    if (busy || !mapOn || !(stale || due)) return; // busy: the picture under way asks again when it is there
    if (!app.isIdle() || app.view.owner === 'film' || !picture.ready) return schedule(500); // never stall a moving camera, nor a film between two shots
    const wait = rush ? 0 : mapGap(due === 'moved', due === 'moved' ? nearCost : mapCost) - (performance.now() - lastMap);
    if (wait > 0) return schedule(wait);
    rush = false; busy = true;
    let there = false;
    // the close picture first whenever the map shows it: a fresh whole-campus picture under a stale close one would not show
    try { there = await (due ? renderNear() : renderMap()); } catch (e) { console.warn('the map picture did not come', e); if (due) nearStale = true; else stale = true; } // a lost WebGL context
    busy = false;
    if (gone) return;
    drawDue = true; if (mapOn) drawMap(); // now: the view may be still, with no frame to come
    if (!there) schedule(1000);
    else if (stale || nearDue()) schedule(0); // the other picture, after its gap
  }
  /** A tile came in: the pictures that do not show it yet are old. */
  function onTile({ tile }) {
    if (app.away) return; // hidden: leaving the other place asks for new pictures
    const whole = addsToMap(tile, held, 1), close = !!nearFor && addsToMap(tile, nearHeld, 2, nearFor);
    if (whole) stale = true;
    if (close) nearStale = true;
    if (whole || close) schedule(250);
  }
  /** Another place is there in whole (`fresh`: the old pictures show a place that is gone), or one more part of it. */
  function onGround({ fresh }) {
    stale = nearStale = drawDue = true; held = nearHeld = heldBy([]);
    if (fresh) { ext = near = nearFor = null; rush = true; }
    schedule(fresh ? 0 : 250);
  }
  function onComplete() { stale = true; nearStale = true; rush = true; schedule(0); }

  // ---- the minimap: centred on the focus, north up, zoomed by mode (mapSpan) ----
  function drawMap() {
    const W = screen.width, H = screen.height;
    // hidden (folded behind the compass on a phone, or under the welcome card): keep the request for when it shows
    if (!W || !H || !view.clientWidth) return;
    drawDue = false; lastDraw = performance.now();
    app.focus(_f);
    if (isDrawn()) {
      if (!drawn) return;
      const mode = app.state.mode, px = W / view.clientWidth, place = app.away ?? 'campus';
      if (style === 'compass' && mode === 'walk') streetName = drawn.streetAt(place, _f.x, _f.z); else streetName = '';
      drawnView = drawn.draw(sctx, { style, night: night(), place, mode, at: [_f.x, _f.z], away: eyeAway(), heading: (app.heading() - CONV) * Math.PI / 180, px, places: app.places ?? [], rooms: ROOMS[place] ?? [], way: app.nav?.ahead, street: streetName });
      return;
    }
    const span = pictureSpan();
    const e = shownExt = centredExtent(_f.x, _f.z, span), k = W / span;
    sctx.setTransform(1, 0, 0, 1, 0, 0);
    sctx.fillStyle = PAPER_CSS; sctx.fillRect(0, 0, W, H);
    if (ext) {
      const m = ext.size / MAP_PX; // metres per picture pixel
      sctx.imageSmoothingEnabled = true; sctx.imageSmoothingQuality = 'high';
      sctx.drawImage(pic, (e.x0 - ext.x0) / m, (e.z0 - ext.z0) / m, span / m, span / m, 0, 0, W, H);
    }
    if (near && (span <= NEAR_SPAN || style === 'photo')) { // the same range that keeps it fresh: a stale one never covers newer tiles
      sctx.imageSmoothingEnabled = true; sctx.imageSmoothingQuality = 'high';
      sctx.drawImage(nearPic, (near.x0 - e.x0) * k, (near.z0 - e.z0) * k, near.size * k, near.size * k);
    }
    if (ext || near) {
      sctx.fillStyle = 'rgba(244,242,236,.15)'; sctx.fillRect(0, 0, W, H); // a light veil so the paths and the arrow lead
    }
    if (walks && !app.away) { // the campus's own
      const px = W / view.clientWidth; // device pixels per CSS pixel
      sctx.setTransform(k, 0, 0, k, -e.x0 * k, -e.z0 * k);
      sctx.lineCap = 'round'; sctx.lineJoin = 'round';
      sctx.strokeStyle = 'rgba(60,62,66,.35)'; sctx.lineWidth = 4.2 * px / k; sctx.stroke(streets);
      sctx.strokeStyle = 'rgba(60,62,66,.3)'; sctx.lineWidth = 2.6 * px / k; sctx.stroke(walks);
      sctx.strokeStyle = '#fbf3d6'; sctx.lineWidth = 2.8 * px / k; sctx.stroke(streets);
      sctx.strokeStyle = '#ffffff'; sctx.lineWidth = 1.4 * px / k; sctx.stroke(walks);
    }
    if (style === 'photo') {
      const px = W / view.clientWidth;
      sctx.setTransform(1, 0, 0, 1, 0, 0);
      if (night()) { sctx.globalCompositeOperation = 'multiply'; sctx.fillStyle = '#5b6b92'; sctx.fillRect(0, 0, W, H); sctx.globalCompositeOperation = 'source-over'; }
      for (const r of ROOMS[app.away ?? 'campus'] ?? []) drawRoom(sctx, r, (x, z) => [(x - e.x0) * k, (z - e.z0) * k], k, px);
    }
    const way = app.nav?.ahead;
    if (way) drawWay(way, e, k, W, H);
    const due = mapOn && nearDue();
    if (due === 'moved' || (due && !timer)) schedule(500); // walked off the close picture: a new one once the view rests
  }
  /** The walking route still ahead, over the paths, and a dot where it ends: at the map's edge when that lies outside. */
  function drawWay(way, e, k, W, H) {
    const px = W / view.clientWidth;
    sctx.setTransform(1, 0, 0, 1, 0, 0); sctx.lineCap = 'round'; sctx.lineJoin = 'round';
    sctx.beginPath();
    way.forEach(([x, z], i) => { sctx[i ? 'lineTo' : 'moveTo']((x - e.x0) * k, (z - e.z0) * k); });
    sctx.strokeStyle = '#fff'; sctx.lineWidth = 6 * px; sctx.stroke();
    sctx.strokeStyle = '#1868e8'; sctx.lineWidth = 3.5 * px; sctx.stroke();
    const [gx, gz] = way.at(-1), m = 7 * px, cx = W / 2, cy = H / 2, dx = (gx - e.x0) * k - cx, dy = (gz - e.z0) * k - cy;
    const f = Math.min(1, (cx - m) / Math.max(1e-6, Math.abs(dx)), (cy - m) / Math.max(1e-6, Math.abs(dy)));
    sctx.beginPath(); sctx.arc(cx + dx * f, cy + dy * f, 4.5 * px, 0, 7);
    sctx.fillStyle = '#1868e8'; sctx.fill(); sctx.strokeStyle = '#fff'; sctx.lineWidth = 2 * px; sctx.stroke();
  }
  function updateMarks(h = app.heading()) {
    if (!mapOn) return;
    drawDue = true;
    const turns = !!STYLES[style]?.turns, g = turns ? 0 : Math.round((h - CONV) * 2) / 2; // grid bearing; the map is drawn grid north up
    const fov = Math.min(150, Math.round(horizontalFov(camera.fov, aspect)));
    if (g === shown.g && fov === shown.fov) return;
    shown.g = g; shown.fov = fov;
    turn.setAttribute('transform', turns ? `translate(0 ${(STYLES[style].ahead - 0.5) * 100})` : `rotate(${g})`);
    const r = 30, a0 = (-fov / 2) * Math.PI / 180, a1 = (fov / 2) * Math.PI / 180;
    const p = (a) => `${(Math.sin(a) * r).toFixed(1)} ${(-Math.cos(a) * r).toFixed(1)}`;
    wedge.setAttribute('d', `M0 0 L${p(a0)} A${r} ${r} 0 0 1 ${p(a1)} Z`);
  }

  // ---- moving the view from the map ----
  function moveTo(x, z, duration) {
    const mode = app.state.mode;
    if (mode === 'orbit') {
      const t = controls.target, off = _d.copy(camera.position).sub(t);
      const y = app.world.groundAt(x, z, null, { builtOnly: true }) ?? app.world.roughGroundAt(x, z) ?? t.y;
      const next = new THREE.Vector3(x, y, z);
      app.world.prioritize?.(x, z);
      app.flyTo({ position: next.clone().add(off), target: next }, { duration, land: true }); // land: keeps the camera above the ground there
    } else if (mode === 'walk') {
      // the same floor inside a building; a building with no inside to stand in: the open ground nearest outside it,
      // facing it, never its roof (#584); a parking deck's top level stands
      const y = standY(app.rooms.volumes, x, z, app.player.position), at = app.player.position;
      const outside = () => outsideRoof(app.rooms.volumes, x, z, y, (px, pz) => app.world.groundsAt(px, pz), { deck: isDeck(app.world.topAt(x, z)) });
      app.player.teleport(x, z, y, { outside }).then(ok => { if (ok && (at.x !== x || at.z !== z)) app.player.faceToward(x, z); });
    } else {
      camera.position.x = x; camera.position.z = z; app.invalidate();
    }
  }
  function onMapClick(e) {
    const r = view.getBoundingClientRect(); // a click, not a frame: one layout read is fine
    if (isDrawn()) {
      if (!drawnView) return;
      const to = drawnView.from((e.clientX - r.left) / r.width * drawnView.w, (e.clientY - r.top) / r.height * drawnView.h);
      return moveTo(to.x, to.z, 0.9);
    }
    if (!shownExt) return;
    const { x, z } = mapToWorld((e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height, shownExt, 1);
    moveTo(x, z, 0.9);
  }
  const KEYS = { ArrowUp: [0, -1], ArrowDown: [0, 1], ArrowLeft: [-1, 0], ArrowRight: [1, 0] };
  function onMapKey(e) {
    const k = KEYS[e.key];
    if (!k || e.ctrlKey || e.altKey || e.metaKey) return;
    e.preventDefault(); e.stopPropagation(); // keep the walk and fly keys from moving the player too
    app.focus(_f);
    moveTo(_f.x + k[0] * KEY_STEP, _f.z + k[1] * KEY_STEP, 0);
  }
  view.addEventListener('click', onMapClick);
  view.addEventListener('keydown', onMapKey);

  // ---- map on and off ----
  function setMap(on) {
    on = !!on;
    if (on === mapOn) return;
    mapOn = on; map.hidden = !on; save(on);
    if (on) { shown.g = NaN; updateMarks(); fitScreen(); if (stale) schedule(0); }
    syncCompass();
    app.emit('hud:map', { on });
  }
  close.addEventListener('click', () => {
    const had = document.activeElement === close;
    setMap(false);
    if (had) compass.focus(); // focus was on the button that just disappeared
  });

  // ---- events ----
  const offs = [
    app.on('camera', () => { pending = true; updateMarks(updateCompass()); }),
    app.on('frame', ({ time }) => { if (drawDue && mapOn && time - lastDraw >= DRAW_MS) drawMap(); }),
    app.on('frame', ({ time }) => {
      if (!pending || time - lastReadout < READOUT_MS) return;
      pending = false; lastReadout = time;
      updateScale(); updateReadout();
    }),
    app.on('mode', () => { pending = true; lastReadout = -Infinity; drawDue = true; }),
    app.on('resize', ({ height }) => { canvasH = app.canvas.clientHeight || height; aspect = camera.aspect; pending = true; shown.fov = NaN; }),
    app.on('tile', onTile), app.on('sun', () => { drawDue = true; }), app.on('places', () => { drawDue = true; }),
    app.on('route', () => { drawDue = true; app.invalidate(); }),
    app.on('level', ({ square }) => square.tiles.forEach(tile => onTile({ tile }))),
    app.on('scene:complete', onComplete), app.on('ground', onGround),
    app.on('scene:start', () => { stale = nearStale = true; held = nearHeld = heldBy([]); }),
  ];
  updateMarks(updateCompass()); setStyle(style);
  if (app.state.ready) schedule(0);

  return {
    setMap, setStyle, drawMap,
    get picture() { return { near: near && { ...near }, due: nearDue(), stale, cost: mapCost, nearCost }; },
    get map() { return mapOn; },
    setVisible(on) { root.hidden = !on; },
    dispose() {
      for (const off of offs) off();
      clearTimeout(timer); timer = 0;
      gone = true; picture.dispose();
      root.remove(); readout.remove();
    },
  };
}
