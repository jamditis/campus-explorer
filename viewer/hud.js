// Heads-up display over the 3D view: compass, scale bar and a top-down minimap, and the position readout in the
// info panel (#info-position).
// DOM only, except the minimap picture, which is the model itself drawn once from above into a
// render target and kept as a static image until tiles change.
import * as THREE from 'three';
import { CAMPUS, compassPoint, convergenceDeg, formatLatLon, localToLatLon } from './geo.js';
import {
  metresPerPixel, niceScale, formatScale, formatElevation, mapExtent, mapToWorld,
  northOffset, northYaw, horizontalFov, headingLabel, toneMapToSrgb, mapSpan, centredExtent,
} from './hud-math.js';
import { standY, outsideRoof, isDeck } from './rooms-math.js';
import { exposureAt } from './haze-math.js';

const DRAW_MS = 50;            // the minimap redraws at most 20 times a second while the view moves
const READOUT_MS = 200;        // position and scale update at most 5 times a second
const MAP_GAP_MS = 2000;       // re-render the map picture at most every 2 s while tiles arrive
const NEAR_M = 400;            // the close picture round the focus, in metres: a walk's 220 m map at 1.3 to 2.6 px a metre
const NEAR_SPAN = 280;          // the map uses and refreshes the close picture when it shows this many metres or fewer
const NEAR_MOVE = 50;          // redraw the close picture once the focus is this far from its middle
const KEY_STEP = 20;           // metres per arrow key press on the map
const PAPER = [233, 236, 239]; // map background where the model has nothing
const PAPER_CSS = `rgb(${PAPER.join(',')})`;
const STORE = 'campus-map';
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
  const { camera, controls, renderer } = app;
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
    let y = null;
    if (mode === 'orbit') {
      _f.copy(controls.target);
      y = app.world.groundAt(_f.x, _f.z, null, { builtOnly: true }); // builtOnly: never stall a frame
    } else {
      _f.copy(mode === 'walk' && app.player.placed ? app.player.position : camera.position);
      y = _f.y;
    }
    const { lat, lon } = localToLatLon(_f.x, _f.z);
    setText(where, 'where', mode === 'fly' ? 'Camera' : '');
    setText(latlon, 'latlon', formatLatLon(lat, lon));
    setText(elev, 'elev', y === null ? '' : formatElevation(y));
  }

  // ---- minimap picture ----
  let ext = null, target = null, buffer = null, stale = true, timer = 0, lastMap = -Infinity, rush = false;
  let mapCost = 0; // milliseconds the last map picture took: it draws the whole campus and reads the pixels back
  let nearCost = 0; // the same for the close picture, which draws far less
  const canFloat = renderer.extensions.has('EXT_color_buffer_float');
  const ctx = pic.getContext('2d'), nctx = nearPic.getContext('2d'), sctx = screen.getContext('2d');
  let near = null, nearStale = true; // the close picture's extent; tiles changed since it was drawn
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

  /** Draw the campus from straight above into the picture. Returns false if there is nothing to draw. */
  function renderMap() {
    const b = app.bounds;
    if (b.isEmpty() || !isFinite(b.min.x) || !isFinite(b.max.y)) return false;
    const e = mapExtent(b.min.x, b.min.z, b.max.x, b.max.z);
    mapCost = render(e, ctx);
    ext = e; stale = false;
    return true;
  }
  /** The close picture, centred on the focus. */
  function renderNear() {
    if (app.bounds.isEmpty() || !isFinite(app.bounds.max.y)) return false;
    app.focus(_f);
    const e = centredExtent(_f.x, _f.z, NEAR_M);
    nearCost = render(e, nctx);
    near = e; nearStale = false;
    return true;
  }
  /**
   * Whether the map's zoom wants the close picture: 'moved' when it is missing or off-centre (the map would show the
   * blurry picture), 'stale' when tiles changed under it, else false.
   */
  function nearDue() {
    if (mapSpan(app.state.mode, camera.position.distanceTo(controls.target)) > NEAR_SPAN) return false; // walking, and orbit close in
    if (!near) return 'moved';
    app.focus(_f);
    if (Math.max(Math.abs(_f.x - near.x0 - NEAR_M / 2), Math.abs(_f.z - near.z0 - NEAR_M / 2)) > NEAR_MOVE) return 'moved';
    return nearStale ? 'stale' : false;
  }
  function render(e, into) {
    const b = app.bounds, half = e.size / 2;
    const cx = e.x0 + half, cz = e.z0 + half, top = b.max.y + 100;
    const began = performance.now();
    const cam = new THREE.OrthographicCamera(-half, half, half, -half, 1, top - b.min.y + 200);
    cam.up.set(0, 0, -1); // north (-Z) at the top of the picture, east to the right
    cam.position.set(cx, top, cz); cam.lookAt(cx, b.min.y, cz);
    cam.updateMatrixWorld(); cam.updateProjectionMatrix();
    if (!target) {
      // render targets skip tone mapping and sRGB output in three.js; read linear floats and do both here
      target = new THREE.WebGLRenderTarget(MAP_PX, MAP_PX, { type: canFloat ? THREE.FloatType : THREE.UnsignedByteType });
      buffer = canFloat ? new Float32Array(MAP_PX * MAP_PX * 4) : new Uint8Array(MAP_PX * MAP_PX * 4);
    }
    // keep the background clear so empty ground shows as paper, then put everything back as it was
    const prevTarget = renderer.getRenderTarget(), prevColor = renderer.getClearColor(new THREE.Color());
    const prevAlpha = renderer.getClearAlpha(), prevBg = app.scene.background;
    app.scene.background = null; renderer.setClearColor(0x000000, 0);
    try {
      app.renderPlain(cam, target);
      renderer.readRenderTargetPixels(target, 0, 0, MAP_PX, MAP_PX, buffer);
    } finally {
      app.scene.background = prevBg; renderer.setClearColor(prevColor, prevAlpha); renderer.setRenderTarget(prevTarget);
    }
    paint(buffer, canFloat ? 1 : 1 / 255, into);
    lastMap = performance.now();
    drawDue = true; // a new picture under the map
    return lastMap - began;
  }
  function paint(src, k, into) {
    const img = ctx.createImageData(MAP_PX, MAP_PX), dst = img.data, rgb = [0, 0, 0];
    const exposure = exposureAt(90); // the picture is of a clear day at every hour (look.js renderPlain)
    for (let y = 0; y < MAP_PX; y++) {
      const from = (MAP_PX - 1 - y) * MAP_PX * 4, to = y * MAP_PX * 4; // GL rows run bottom up
      for (let x = 0; x < MAP_PX * 4; x += 4) {
        const i = from + x, o = to + x;
        // nothing drawn: the cleared colour exactly. Alpha alone is no test: the ground's shaders write low alpha, which
        // turned the whole campus ground into blank paper
        if (src[i + 3] === 0 && src[i] === 0 && src[i + 1] === 0 && src[i + 2] === 0) { dst[o] = PAPER[0]; dst[o + 1] = PAPER[1]; dst[o + 2] = PAPER[2]; }
        else {
          toneMapToSrgb(src[i] * k, src[i + 1] * k, src[i + 2] * k, exposure, rgb);
          dst[o] = rgb[0]; dst[o + 1] = rgb[1]; dst[o + 2] = rgb[2];
        }
        dst[o + 3] = 255;
      }
    }
    into.putImageData(img, 0, 0);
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
  function tryMap() {
    timer = 0;
    const due = mapOn && nearDue();
    if (!mapOn || !(stale || due)) return;
    if (!app.isIdle() || app.view.owner === 'film') return schedule(500); // never stall a moving camera, nor a film between two shots
    // a slow GPU spends at most about 5% of the loading time on map pictures; a walker who stopped where the map has
    // no close picture gets one after a short gap (it draws only 400 m, and only once the view rests)
    const gap = due === 'moved' ? Math.max(300, nearCost * 4) : Math.max(MAP_GAP_MS, mapCost * 20);
    const wait = rush ? 0 : gap - (performance.now() - lastMap);
    if (wait > 0) return schedule(wait);
    rush = false;
    // the close picture first whenever the map shows it: a fresh whole-campus picture under a stale close one would not show
    if (!(due ? renderNear() : renderMap())) schedule(1000);
    else if (stale || nearDue()) schedule(0); // the other picture, after its gap
  }
  function onTile() { stale = true; nearStale = true; schedule(250); }
  function onComplete() { stale = true; nearStale = true; rush = true; schedule(0); }

  // ---- the minimap: centred on the focus, north up, zoomed by mode (mapSpan) ----
  function drawMap() {
    const W = screen.width, H = screen.height;
    // hidden (folded behind the compass on a phone, or under the welcome card): keep the request for when it shows
    if (!W || !H || !view.clientWidth) return;
    drawDue = false; lastDraw = performance.now();
    app.focus(_f);
    const span = mapSpan(app.state.mode, camera.position.distanceTo(controls.target));
    const e = shownExt = centredExtent(_f.x, _f.z, span), k = W / span;
    sctx.setTransform(1, 0, 0, 1, 0, 0);
    sctx.fillStyle = PAPER_CSS; sctx.fillRect(0, 0, W, H);
    if (ext) {
      const m = ext.size / MAP_PX; // metres per picture pixel
      sctx.imageSmoothingEnabled = true; sctx.imageSmoothingQuality = 'high';
      sctx.drawImage(pic, (e.x0 - ext.x0) / m, (e.z0 - ext.z0) / m, span / m, span / m, 0, 0, W, H);
    }
    if (near && span <= NEAR_SPAN) { // the same range that keeps it fresh: a stale one never covers newer tiles
      sctx.imageSmoothingEnabled = true; sctx.imageSmoothingQuality = 'high';
      sctx.drawImage(nearPic, (near.x0 - e.x0) * k, (near.z0 - e.z0) * k, NEAR_M * k, NEAR_M * k);
    }
    if (ext || near) {
      sctx.fillStyle = 'rgba(244,242,236,.15)'; sctx.fillRect(0, 0, W, H); // a light veil so the paths and the arrow lead
    }
    if (walks) {
      const px = W / view.clientWidth; // device pixels per CSS pixel
      sctx.setTransform(k, 0, 0, k, -e.x0 * k, -e.z0 * k);
      sctx.lineCap = 'round'; sctx.lineJoin = 'round';
      sctx.strokeStyle = 'rgba(60,62,66,.35)'; sctx.lineWidth = 4.2 * px / k; sctx.stroke(streets);
      sctx.strokeStyle = 'rgba(60,62,66,.3)'; sctx.lineWidth = 2.6 * px / k; sctx.stroke(walks);
      sctx.strokeStyle = '#fbf3d6'; sctx.lineWidth = 2.8 * px / k; sctx.stroke(streets);
      sctx.strokeStyle = '#ffffff'; sctx.lineWidth = 1.4 * px / k; sctx.stroke(walks);
    }
    const due = mapOn && nearDue();
    if (due === 'moved' || (due && !timer)) schedule(500); // walked off the close picture: a new one once the view rests
  }
  function updateMarks(h = app.heading()) {
    if (!mapOn) return;
    drawDue = true;
    const g = Math.round((h - CONV) * 2) / 2; // grid bearing; the map is drawn grid north up
    const fov = Math.min(150, Math.round(horizontalFov(camera.fov, aspect)));
    if (g === shown.g && fov === shown.fov) return;
    shown.g = g; shown.fov = fov;
    turn.setAttribute('transform', `rotate(${g})`);
    const r = 30, a0 = (-fov / 2) * Math.PI / 180, a1 = (fov / 2) * Math.PI / 180;
    const p = (a) => `${(Math.sin(a) * r).toFixed(1)} ${(-Math.cos(a) * r).toFixed(1)}`;
    wedge.setAttribute('d', `M0 0 L${p(a0)} A${r} ${r} 0 0 1 ${p(a1)} Z`);
  }

  // ---- moving the view from the map ----
  function moveTo(x, z, duration) {
    const mode = app.state.mode;
    if (mode === 'orbit') {
      const t = controls.target, off = _d.copy(camera.position).sub(t);
      const y = app.world.groundAt(x, z, null, { builtOnly: true }) ?? t.y;
      const next = new THREE.Vector3(x, y, z);
      app.world.prioritize?.(x, z);
      app.flyTo({ position: next.clone().add(off), target: next }, { duration, land: true }); // land: keeps the camera above the ground there
    } else if (mode === 'walk') {
      // the same floor inside a building; a building with no inside to stand in: the open ground nearest outside it,
      // facing it, never its roof (#584); a parking deck's top level stands
      const y = standY(app.rooms.volumes, x, z, app.player.position);
      const out = outsideRoof(app.rooms.volumes, x, z, y, (px, pz) => app.world.groundsAt(px, pz), { deck: isDeck(app.world.topAt(x, z)) });
      if (!out) app.player.teleport(x, z, y);
      else app.player.teleport(out.x, out.z).then(ok => { if (ok) app.player.faceToward(x, z); });
    } else {
      camera.position.x = x; camera.position.z = z; app.invalidate();
    }
  }
  function onMapClick(e) {
    if (!shownExt) return;
    const r = view.getBoundingClientRect(); // a click, not a frame: one layout read is fine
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
    app.on('tile', onTile),
    app.on('scene:complete', onComplete),
    app.on('scene:start', () => { stale = true; }),
  ];
  updateMarks(updateCompass());
  if (app.state.ready) schedule(0);

  return {
    setMap,
    get map() { return mapOn; },
    setVisible(on) { root.hidden = !on; },
    dispose() {
      for (const off of offs) off();
      clearTimeout(timer); timer = 0;
      target?.dispose(); target = null;
      root.remove(); readout.remove();
    },
  };
}
