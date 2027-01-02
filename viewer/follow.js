// Follow me: the phone's GPS position and compass drive the walk camera.
// The position never leaves the device: nothing here sends it, and only the opt-in sensor log (?sensors=1) keeps it.
import * as THREE from 'three';
import { CAMPUS, convergenceDeg, latLonToLocal, formatDistance } from './geo.js';
import { standY } from './rooms-math.js';
import { walkNear } from './route-math.js';
import { createSensorLog } from './sensorlog.js';
import { DECLINATION, orientHeading, easeAngle, angleDiff, createCourseCheck, yawForBearing, createTrack, campusCheck, otherPlace, AREAS, navd88, pickLevel } from './follow-math.js';

const CONV = convergenceDeg(CAMPUS.lat, CAMPUS.lon);
const WEAK_M = 80;        // a fix less accurate than this is not used
const WALK_M = 8;         // metres from a fix under a roof to a walk that may pass there, under a bridge or a canopy
// iOS reports altitude over mean sea level, the W3C ellipsoid height elsewhere (follow-math.js navd88)
const ORTHOMETRIC = /iP(hone|ad|od)/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);

/** Builds the "Use my location" button for walk mode. Returns { start, stop, get active }. */
export function createFollow(app) {
  const { player, scene } = app;
  const overlay = document.getElementById('overlay');
  const box = document.createElement('div'); box.className = 'follow'; box.hidden = true;
  const button = document.createElement('button');
  button.type = 'button'; button.className = 'follow-btn'; button.setAttribute('aria-pressed', 'false');
  button.innerHTML = '<svg class="follow-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M21 3 3 10.5l7.5 3 3 7.5z"/></svg><span class="follow-main">Use my location</span>';
  const info = document.createElement('span'); info.className = 'follow-info'; info.setAttribute('aria-live', 'polite');
  const go = document.createElement('button'); go.type = 'button'; go.className = 'follow-btn follow-go'; go.hidden = true; // to the place where the visitor is
  box.append(button, info, go); overlay.append(box);
  const label = button.querySelector('.follow-main');
  const sensors = createSensorLog(box); // null unless ?sensors=1 (#271)

  // the accuracy circle on the ground around the walker
  const ring = new THREE.Mesh(
    new THREE.RingGeometry(0.92, 1, 64).rotateX(-Math.PI / 2),
    new THREE.MeshBasicMaterial({ color: '#2f80ed', transparent: true, opacity: 0.55, depthWrite: false }),
  );
  ring.name = 'follow-accuracy'; ring.visible = false; ring.renderOrder = 2; scene.add(ring);

  const track = createTrack();
  let course = createCourseCheck(), correction = 0; // #271: degrees taken off the compass, eased toward course.target
  const here = () => app.away ?? 'campus'; // `shown`: the place in which the view was at the visitor's own position, until it moves on there
  let active = false, starting = false, shown = null, gen = 0, moveSeq = -1, watch = null, placing = false, placed = false, missing = false, accuracy = 0;
  let heading = null, pitch = null, wantHeading = null, wantPitch = 0, offset = null, lastOrient = 0, altitude = null, altAccuracy = null;
  const orientEvent = 'ondeviceorientationabsolute' in window ? 'deviceorientationabsolute' : 'deviceorientation';

  const say = text => { info.textContent = text; };

  function onOrient(e) {
    const angle = screen.orientation?.angle ?? window.orientation ?? 0;
    const o = orientHeading(e, offset, (e.timeStamp - lastOrient) / 1000, angle);
    sensors?.orient(e, o, o ? o.magnetic + DECLINATION : null, angle);
    if (!o) return;
    offset = o.offset;
    lastOrient = e.timeStamp;
    wantHeading = o.magnetic + DECLINATION;
    wantPitch = Math.max(-60, Math.min(45, o.pitch));
    player.guide && (player.guide.look = false);
  }

  function onFix(p) {
    if (!active) return;
    const { latitude, longitude, accuracy: acc } = p.coords;
    const { x, z } = latLonToLocal(latitude, longitude);
    sensors?.fix(p.coords, x, z, Date.now() - p.timestamp, correction);
    const b = app.bounds, town = app.away === 'bloomfield';
    const where = town ? campusCheck(x, z, AREAS.bloomfield, 0) : campusCheck(x, z, { x0: b.min.x, x1: b.max.x, z0: b.min.z, z1: b.max.z }); // the town ends at its edge
    const other = where.on || acc > WEAK_M ? null : otherPlace(x, z, app.away);
    offer(other && { to: other, x, z });
    if (!where.on) {
      say(other ? `You are ${other === 'campus' ? 'on the campus' : 'in Bloomfield'}` : `${formatDistance(where.distance)} from ${town ? 'Bloomfield' : 'the campus'}`);
      return;
    }
    if (acc > WEAK_M) { say(`Weak GPS · ±${Math.round(acc)} m`); return; }
    accuracy = acc;
    altitude = navd88(p.coords.altitude, ORTHOMETRIC); altAccuracy = p.coords.altitudeAccuracy;
    const s = track.add(p.timestamp / 1000, x, z, acc);
    const my = ++fixes, of = gen; // once per fix: the frames glide to it
    aimAt(s.x, s.z, standY(app.rooms.volumes, s.x, s.z, player.position), placed ? player.position.y : null, aim).then(to => { if (my === fixes && of === gen) aim = to; });
    if (wantHeading !== null) course.fix(p.timestamp / 1000, p.coords.heading, p.coords.speed, acc, wantHeading);
    say(`±${Math.round(acc)} m`);
    if (placed && app.away && !app.world.isReady(s.x, s.z) && !app.world.groundsAt(s.x, s.z).length) { placed = false; if (player.guide) Object.assign(player.guide, { x: player.position.x, z: player.position.z }); } // the town's ground there has left the page (loan.js): the walker stays until it is back
    if (!placed && !placing) place(s.x, s.z);
    // the level to walk on (ground, a deck, a floor): nearest the phone's altitude when that is good, else the walker's own
    // read at the walker's own point: a level there other than its own is another storey over the same spot (a deck,
    // a floor), never the next stretch of a slope
    else if (placed && player.guide) { const at = player.position, lv = levelAt(at.x, at.z, at.y); player.guide.y = lv?.by === 'altitude' ? lv.y : null; }
  }

  /** The button that goes to the place where the visitor is, `at` { to, x, z }; null: none. Once there, Follow me goes on. */
  function offer(at) {
    go.hidden = !at; if (!at) return;
    const text = at.to === 'campus' ? 'Go to the campus' : 'Go to Bloomfield'; if (go.textContent !== text) go.textContent = text;
    go.onclick = async () => {
      stop();
      const { to, x, z } = at, stand = async () => { await app.setMode('walk', { at: { x, y: null, z } }); shown = to; }; // the view is at the visitor's position before the first fix there
      await (to === 'campus' ? app.toMontclair(undefined, stand, { x, z }) : app.toBloomfield({ at: { x, z }, stand }));
      if (here() === to && app.state.mode === 'walk') await start();
    };
  }

  /** The lowest surface at (x, z): a person with a phone is on the ground or the ground floor, not on a roof. */
  function lowestAt(x, z) {
    let y = app.world.groundAt(x, z), low = y;
    for (let i = 0; i < 8 && y !== null; i++) { y = app.world.groundAt(x, z, y - 0.3); if (y !== null) low = y; }
    return low;
  }

  // the point to stand at for a fix at (x, z): itself, or before a building with no inside to stand in (y: standY; landing.js aim).
  // A good altitude, or the walker's own level (`current`), on the top surface there keeps it: a parking deck's top
  // level, not a roof. A walk of the path map that passes under it and is nearer than that place comes first: a visitor
  // under a railway bridge stays under it.
  const aimAt = async (x, z, y, current = null, prev = null) => {
    const top = app.world.groundsAt(x, z)[0], lv = levelAt(x, z, current);
    if (lv && top !== undefined && Math.abs(lv.y - top) < 0.3) return { x, z };
    const out = y === null ? await app.landing.aim(x, z, prev) : { x, z }; if (out.x === x && out.z === z) return out;
    const walk = app.route.graph && walkNear(app.route.graph, x, z, WALK_M), lies = walk && walk.distance <= Math.hypot(out.x - x, out.z - z) ? app.world.groundsAt(walk.x, walk.z) : [];
    return lies.length > 1 && app.landing.stands(walk.x, lies.at(-1), walk.z) ? { x: walk.x, z: walk.z } : out;
  };
  let aim = null, fixes = 0;
  const levelAt = (x, z, current = null) => pickLevel(app.world.groundsAt(x, z), { altitude, accuracy: altAccuracy, current });

  async function place(x, z) {
    const my = gen, nth = fixes; let stood = null;
    placing = true; shown = here(); // the camera moves to the user's position from here on
    try {
      // a building with an interior: its ground floor (standY); elsewhere the lowest surface, not a roof
      const y = standY(app.rooms.volumes, x, z);
      // a building with no inside to stand in: before it, never on its roof (#584)
      const fx = x, fz = z, outside = async () => { await app.landing.bring(); const out = stood = await aimAt(fx, fz, y); if (my === gen && nth === fixes) aim = out; /* a newer fix has its own */ return out.x === fx && out.z === fz ? null : out; };
      let move = player.teleport(x, z, y, { outside, quiet: missing }); moveSeq = player.moveSeq;
      let ok = await move;
      if (my !== gen) return;
      missing = ok === null; // the next fix asks again, and the visitor was told
      if (ok) ({ x, z } = player.position);
      // the level nearest the phone's altitude; with no good altitude, inside an interior its ground floor (standY), else the lowest surface
      const level = ok ? levelAt(x, z) : null;
      const low = ok && !level && y === null ? lowestAt(x, z) : null;
      const to = level ? level.y : low !== null && low < player.position.y - 1 ? low : null;
      if (to !== null && Math.abs(to - player.position.y) > 0.3) { move = player.teleport(x, z, to); moveSeq = player.moveSeq; ok = await move; }
      if (my !== gen) return;
      // outside: looking as the landing rule does, at the building or along its front (with a compass the phone's own heading turns the view)
      if (ok && wantHeading === null && (x !== fx || z !== fz)) { const { x: lx, z: lz } = stood?.face ?? { x: fx, z: fz }; player.faceToward(lx, lz); }
      if (ok) { placed = true; player.guide = { x, z, look: wantHeading === null }; }
      else if (ok === false) say('Not in the model yet');
    } finally { if (my === gen) placing = false; }
  }

  function onError(err) {
    const text = err.code === 1 ? 'Location is off for this site'
      : err.code === 3 ? 'No GPS signal' : 'No location';
    say(text); app.toast(text);
    if (err.code === 1) stop();
  }

  async function start() {
    if (active || starting) return;
    if (!('geolocation' in navigator)) { app.toast('No location in this browser'); return; }
    const my = ++gen; starting = true;
    app.view.take('follow'); // follow me drives the walker: it stops the tour, the film or measure
    try {
      // iOS asks for motion access only from a tap, so this comes before anything else awaits
      const ask = window.DeviceOrientationEvent?.requestPermission;
      if (typeof ask === 'function') {
        try { if (await ask.call(DeviceOrientationEvent) !== 'granted') app.toast('Drag to look around'); }
        catch { /* not from a tap, or refused */ }
      }
    } finally { starting = false; }
    // the user may have left walk mode or tapped stop while the prompt was open
    if (my !== gen || app.state.mode !== 'walk') { if (my === gen) app.view.release('follow'); return; }
    active = true; placed = missing = false; aim = null; track.reset(); course = createCourseCheck(); correction = 0; heading = pitch = wantHeading = offset = altitude = altAccuracy = null;
    button.setAttribute('aria-pressed', 'true'); button.classList.add('on'); document.body.classList.add('following');
    label.textContent = 'Stop following';
    say('Finding you…'); app.route.loadGraph(); // the walks, for the first fix (place)
    sensors?.start();
    addEventListener(orientEvent, onOrient);
    watch = navigator.geolocation.watchPosition(onFix, onError, { enableHighAccuracy: true, maximumAge: 1000, timeout: 20000 });
  }

  function stop() {
    gen++;
    app.view.release('follow');
    if (placing) { player.cancelMove(moveSeq); placing = false; }
    if (watch !== null) navigator.geolocation.clearWatch(watch);
    watch = null; active = false; placed = false; aim = null; track.reset();
    removeEventListener(orientEvent, onOrient);
    player.guide = null; ring.visible = false;
    sensors?.stop();
    button.setAttribute('aria-pressed', 'false'); button.classList.remove('on'); document.body.classList.remove('following');
    label.textContent = 'Use my location';
    say(''); offer(null); app.invalidate();
  }

  button.onclick = () => (active || starting ? stop() : start());
  // a move to a place, the overview or a share link takes the view away from the user's position
  // (a move in another place does not: the way back can lead to that position)
  app.on('fly', () => { if (!active && shown === here()) shown = null; });
  // sit under the header, whose height changes with the screen width (it wraps on a phone), and which is gone while the film of a trip plays
  function placeBox() {
    const bottom = document.getElementById('top')?.getBoundingClientRect().bottom ?? 0;
    box.style.top = `${Math.round(Math.max(0, bottom)) + 8}px`;
  }
  new ResizeObserver(placeBox).observe(document.getElementById('top'));
  // body.walking: on a phone, walk mode folds the panels away from the view (style.css, "Walk mode on a phone")
  app.on('mode', ({ mode }) => { box.hidden = mode !== 'walk'; document.body.classList.toggle('walking', mode === 'walk'); });
  // the view owner (app.view): the tour, the film or measure taking the view, or leaving walk mode (a move to a place
  // switches to orbit) stops it. The user drags to look while following (without a compass the view turns only that
  // way), so input on the view leaves it running (userDriven)
  app.view.define('follow', { stop: () => { if (active || starting) stop(); }, mode: 'walk', userDriven: true });

  app.on('frame', ({ dt }) => {
    if (!active || !placed || !player.guide) return;
    if (aim) { player.guide.x = aim.x; player.guide.z = aim.z; }
    if (wantHeading !== null) {
      // the course check's correction comes in slowly (15 s), so a wrong one never jerks the view
      correction += angleDiff(correction, course.target) * (1 - Math.exp(-dt / 15));
      heading = easeAngle(heading, wantHeading - correction, dt);
      pitch = pitch === null ? wantPitch : pitch + (wantPitch - pitch) * (1 - Math.exp(-dt * 8));
      player.yaw = yawForBearing(heading, CONV);
      player.pitch = THREE.MathUtils.degToRad(pitch);
    }
    const pos = player.position;
    ring.position.set(pos.x, pos.y + 0.04, pos.z);
    ring.scale.setScalar(Math.max(1, accuracy));
    ring.visible = true;
  });

  return {
    start, stop, get active() { return active; },
    /** True from the first fix until the view moves to a place (a `fly` event): until then the view shows where the user is. */
    get private() { return active || shown === here(); },
    /** Metres, the last fix's accuracy (0 when off). */
    get accuracy() { return active ? accuracy : 0; },
  };
}
