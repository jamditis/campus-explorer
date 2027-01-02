// NJ Transit trains on the campus's own railway, by NJ Transit's schedule for the day (service.js), as late as the live
// data says (live-trains.js), and the clock in Montclair. Loaded once, after the campus (app.js). Where each train is
// comes from trains-math.js (pure, tested), its shape from train-model.js. All trains share nine draw calls: one instanced mesh per kind of part, and the lamps' glow.
// The app draws on demand: while no train is on the line this module sleeps until the next one; while one is, it asks
// for a frame only when a train in view, not hidden behind buildings, has moved about half a pixel since the last one.
import { parseTracks, planDay, trainsOn, carryOn, settle, nextStart, consist, carPose, pointAt, bareTrack, stopKey, parseTrainClock, visitOf, standsAt } from './trains-math.js';
import { timetableOf, serviceDays, nextTrain, readLive, trainRow } from './service.js';
import { followTrains } from './live-trains.js';
import { montclairClock, duskLevel } from './finds-math.js';
import { zoomOf, paceDue } from './shot-math.js';
import { canvasTexture } from './canvas-texture.js';
import { trainParts, BODY, LAMPS, LEAVES } from './train-model.js';
import { paintTrain, SHEET, NUMBERS, NUMBER_STEP } from './train-paint.js';
import { bring, fetchJson } from './fetching.js';

const MAX_TRAINS = 6;
const REACH = { full: 3500, lite: 1200 }; // metres: a train farther off is a few pixels and asks for no frames
const FPS = { full: 60, lite: 30, low: 12 }; // low: a phone with a low battery
const SLEEP_MAX = 30000; // ms: look at the clock again at least this often (the device may have slept)
const HIDDEN_MS = 500; // how often to check whether buildings hide a train
const SHADOW_M = 220, SHADOW_MS = 100; // a train this near the view's focus redraws the shadow map, this often
const WIRE = 5.56, ROOF = 4.28; // the contact wire over the rails as modelled, and the pantograph's base
const NOW = '2026-12-22T16:16:45'; // ?train=now: a busy minute of a weekday, two trains at the platform
const SOON = 60; // minutes before a train from which its live news is asked for
const WAIT_S = 60; // Trains in the menu: a train of the timetable that comes within this is the one to see
const RIDE_IN_S = 14; // else one rides in, about 70 m before its place at first, and stands after so many seconds
const NONE = '2026-12-20T12:00'; // a Sunday, no trains: ?capture without a train clock, so two pictures of a view can be compared
// the stations of the campus's line, and where Watch looks along both tracks from: at the campus station from high over the
// platform's south end, at Montclair Heights from over the level crossing at its north end (chosen from pictures: trees hide the sides)
const STATIONS = {
  msu: { name: 'Campus', position: [-38, 138, -985], target: [-31, 107, -1100] },
  heights: { name: 'Montclair Heights', position: [-425, 127, 196], target: [-450, 115, 286] },
};

/** `late()` runs after each failure of its files: they come when they can. */
export async function createTrains(app, params, late) {
  const { THREE } = app;
  const [lines, service] = await bring(() => Promise.all(['tracks', 'service'].map(f => fetchJson(`./viewer/${f}.json`))), { failed: late });
  const piece = job => app.world.inTurn(job); // the trains come while the visitor walks: a piece of the work after a picture
  const tracks = parseTracks(lines), plan = await piece(() => planDay(service.timetables[0], tracks)); // the ordinary weekday's, for the film
  const { cars } = consist();
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;

  // ---- the clock: the wall clock in Montclair, or a test time that runs on from when the page asked for it ----
  // the test time as if it were UTC, so adding seconds rolls the date over; no daylight change in between
  let testMs = null, askedAt = 0;
  function setClock(text) {
    const t = parseTrainClock(text);
    testMs = t && Date.parse(`${t.date}T00:00:00Z`) + (t.minute * 60 + t.second) * 1000; askedAt = Date.now(); sleepUntil = 0;
    home.plans.clear(); line.plans.clear(); setLive(null); // another time: other days, and what is live now is not
  }
  function clock() {
    const now = Date.now();
    if (testMs === null) return { ...montclairClock(new Date(now)), second: new Date(now).getUTCSeconds() + (now % 1000) / 1000 };
    const d = new Date(testMs + now - askedAt);
    return { day: d.getUTCDay(), minute: d.getUTCHours() * 60 + d.getUTCMinutes(), second: d.getUTCSeconds() + d.getUTCMilliseconds() / 1000, date: d.toISOString().slice(0, 10) };
  }

  // ---- each day's trains, and what the relay says of them ----
  // a line: its timetables (the form of service.json), its stations (as STATIONS), how a day's plan is made, and plans: service day -> { plan, of (what `live` was then), news (text), lead: trains ahead of their new times }
  const home = { service, stations: STATIONS, weekday: plan, plan: (tt, news, had) => planDay(tt, tracks, news, had), plans: new Map() };
  let line = home; // the one that runs: the campus's, or that of the place the visitor is in (`visit`)
  let answer = null, live = null; // the relay's last answer, and what of it still holds
  function dayPlan(date) {
    const { plans } = line, had = plans.get(date);
    if (had && had.of === live) return had;
    const news = live?.days[date] ?? {}, text = JSON.stringify(news);
    if (had?.news === text) { had.of = live; return had; }
    const tt = timetableOf(line.service, date), t = serviceDays(clock()).find(d => d.date === date)?.t ?? -1;
    const next = { plan: tt ? line.plan(tt, news, had && { ...had, t }) : [], of: live, news: text, lead: new Map() };
    if (had) next.lead = carryOn(had.plan, next.plan, t, had.lead);
    plans.set(date, next); state.clear();
    for (const d of plans.keys()) if (plans.size > 3 && d !== date) plans.delete(d);
    return next;
  }
  /** What the relay answered (its form: service.js readLive), or null for the schedule alone. It holds for 10 minutes. */
  function setLive(json) { answer = json; live = readLive(json, Date.now()); sleepUntil = 0; tell(); }
  let sleepUntil = 0;
  /** The trains of an ordinary weekday on the line that runs. */
  const weekday = () => (line.weekday ??= line.plan(line.service.timetables[0], {}));
  // the film (cinema.js) runs a train of its own: a second of the ordinary weekday it starts from, or `held` stands at. `clock(now)`: the seconds
  // since then, for a shot that goes slower than the real clock.
  // The menu's line keeps the real clock
  let filmAt = null;
  function film(second, { held = false, clock: since = null, plan: day = weekday() } = {}) { const asked = performance.now(); filmAt = second === null ? null : { second, held, plan: day, since: since ?? (now => Math.max(0, now - asked) / 1000) }; sleepUntil = 0; }
  let shown = null; // a train beside the timetable, for who asks to see one (`show`): { run, from: its second at first, asked: when that was }
  const filmSecond = now => filmAt.second + (filmAt.held ? 0 : filmAt.since(now));

  // ---- the meshes ----
  const group = new THREE.Group(); group.name = 'trains_formation_and_running_UNVERIFIED'; group.visible = false; group.userData.noShelter = true;
  const uniforms = { trainNight: { value: 0 } };
  // one drawn sheet for windows, letters and stripes; half as large on the lite profile (2.8 MB on the GPU, not 11)
  const scale = app.world.profile === 'lite' ? 0.5 : 1;
  const map = await piece(() => canvasTexture(SHEET.w * scale, g => { g.scale(scale, scale); paintTrain(g); }, SHEET.h * scale));
  map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 8; // a train is seen along its side
  const material = new THREE.MeshStandardMaterial({ map, vertexColors: true, roughness: 0.42, metalness: 0.25 });
  material.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, uniforms);
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 fin; attribute vec2 live; varying vec3 vFin; varying float vFade;') // live: fade, and which number the car has
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvFin = fin.xyz; vFade = live.x;')
      .replace('#include <uv_vertex>', `#include <uv_vertex>\nvMapUv.x += fin.w * live.y * ${NUMBER_STEP.toFixed(6)};`);
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform float trainNight; varying vec3 vFin; varying float vFade;')
      // a train coming or going at the end of the line: a fixed scatter of its pixels, so it needs no blending
      .replace('#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\nif ( fract( dot( gl_FragCoord.xy, vec2( 0.75487767, 0.56984029 ) ) ) >= vFade ) discard;')
      // the sheet's glass is partly clear: only there a window shines and lets the light out, not its frame or the wall
      .replace('#include <map_fragment>', '#include <map_fragment>\nfloat trainGlass = clamp( ( 1.0 - sampledDiffuseColor.a ) / 0.6, 0.0, 1.0 );\ndiffuseColor.a = 1.0;')
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = mix( roughnessFactor, 0.12, vFin.y * trainGlass );')
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance += vec3( 1.0, 0.78, 0.48 ) * trainGlass * max( vFin.x * trainNight * 0.8, vFin.z );');
  };
  material.customProgramCacheKey = () => 'train';
  const { track, parts } = trainParts(THREE), model = {}, meshes = {}; for (const [k, make] of Object.entries(parts)) model[k] = await piece(make);
  const coaches = cars.filter(c => c.kind === 'coach').length;
  const perTrain = { loco: 1, coach: coaches, cab: 1, bogie: (coaches + 1) * 2, leaf: (coaches + 1) * LEAVES.length * 2, pantograph: 1 };
  for (const [kind, n] of Object.entries(perTrain)) {
    const g = model[kind], live = new THREE.InstancedBufferAttribute(new Float32Array(n * MAX_TRAINS * 2), 2);
    live.setUsage(THREE.DynamicDrawUsage); g.setAttribute('live', live);
    const m = meshes[kind] = new THREE.InstancedMesh(g, material, n * MAX_TRAINS);
    m.name = `train_${kind}`; m.instanceMatrix.setUsage(THREE.DynamicDrawUsage); m.frustumCulled = false; m.count = 0;
    m.castShadow = m.receiveShadow = true; group.add(m);
  }
  // the lamps: white ahead, red behind; a small disc each, and a soft glow that grows after dark
  const LAMP_N = 6, WHITE = new THREE.Color('#fff4d8'), RED = new THREE.Color('#ff2412');
  const discs = new THREE.InstancedMesh(new THREE.CircleGeometry(0.09, 12), new THREE.MeshBasicMaterial({ toneMapped: false }), LAMP_N * MAX_TRAINS);
  discs.name = 'train_lamps'; discs.frustumCulled = false; discs.count = 0; discs.setColorAt(0, WHITE); group.add(discs);
  const glowGeo = new THREE.BufferGeometry();
  for (const k of ['position', 'color']) glowGeo.setAttribute(k, new THREE.BufferAttribute(new Float32Array(LAMP_N * MAX_TRAINS * 3), 3).setUsage(THREE.DynamicDrawUsage));
  const glow = new THREE.Points(glowGeo, app.look.throughWeather(new THREE.PointsMaterial({ map: glowTexture(), vertexColors: true, size: 3, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false, toneMapped: false })));
  glow.name = 'train_lamp_glow'; glow.frustumCulled = false; group.add(glow);
  app.scene.add(group);
  /** The train's shaders, once for each quality, built before a train is seen: the film of a trip shows one in its first picture. */
  const shade = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: THREE.BackSide }); // as three.js makes it for the train (WebGLShadowMap)
  let warmed = null; const warm = () => warmed ??= Promise.all([app.look.warm(group.children), app.renderer.shadowMap.enabled && app.look.warm([Object.assign(Object.create(meshes.loco), { material: shade })], true)]);
  app.on('quality', () => { warmed = null; warm(); }); warm();

  // the railway goes on past the model's rails: a plain track there, so a train does not run over a lawn
  const bed = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1 });
  function trackBeyond(routes, shape = track(bareTrack({ routes }))) {
    const m = new THREE.Mesh(shape, bed);
    m.name = 'track_beyond_the_modelled_rails_UNVERIFIED'; m.receiveShadow = true; m.matrixAutoUpdate = false;
    app.scene.add(m); app.look.arrive([m]); return m;
  }
  const bare = await piece(() => bareTrack(tracks)), laid = await piece(() => track(bare)), beyond = await piece(() => trackBeyond(tracks.routes, laid));

  // ---- one train's parts ----
  const _m = new THREE.Matrix4(), _o = new THREE.Matrix4(), _q = new THREE.Quaternion(), _e = new THREE.Euler(0, 0, 0, 'YXZ'), _p = new THREE.Vector3(), _s = new THREE.Vector3(), _v = new THREE.Vector3(), _c = new THREE.Color();
  const pose = {}, _a = [], _b = [];
  const count = {};
  function put(kind, matrix, fade, number = 0) {
    const m = meshes[kind], i = count[kind]++, live = m.geometry.attributes.live.array;
    m.setMatrixAt(i, matrix); live[i * 2] = fade; live[i * 2 + 1] = number;
  }
  /** The matrix of a pose { x, y, z, yaw, pitch }. */
  const matrixOf = (p, out) => out.compose(_p.set(p.x, p.y, p.z), _q.setFromEuler(_e.set(-p.pitch, p.yaw, 0)), _s.set(1, 1, 1));
  function place(t) {
    const route = tracks.routes[t.route];
    // the platform's side in the car's frame: +x is on the left of a train that goes the way its +z end points
    const open = t.doors ? { side: (t.doors.side === 'left' ? 1 : -1) * route.away, by: t.doors.open * BODY.doorSlide } : null;
    const first = parseInt(t.run.train, 10) || 0; // the numbers its cars wear: the same as long as it runs
    cars.forEach((car, c) => {
      matrixOf(carPose(route, t.s, car, pose), _m);
      put(car.kind, _m, t.fade, (first + c) % NUMBERS[car.kind].length);
      if (car.kind !== 'loco') for (const e of [-1, 1]) { // each bogie turns with the rails under it; the locomotive has its own
        const s = t.s + route.away * (car.at + e * car.bogies / 2);
        pointAt(route, s + 1.3, _a); pointAt(route, s - 1.3, _b);
        const dx = _a[0] - _b[0], dz = _a[2] - _b[2];
        pose.x = (_a[0] + _b[0]) / 2; pose.y = (_a[1] + _b[1]) / 2; pose.z = (_a[2] + _b[2]) / 2; pose.yaw = Math.atan2(dx, dz); pose.pitch = Math.atan2(_a[1] - _b[1], Math.hypot(dx, dz));
        put('bogie', matrixOf(pose, _o), t.fade);
      }
      if (car.kind === 'loco') {
        // the wire ends past Great Notch (OpenStreetMap), so a train to or from Little Falls runs with it down
        _o.makeScale(1, t.run.through ? 0.12 : WIRE - ROOF, 1).setPosition(0, ROOF, 0);
        put('pantograph', _o.premultiply(_m), t.fade);
      } else for (const side of [1, -1]) for (const l of LEAVES) {
        const z = l.z + (open?.side === side ? l.way * open.by : 0);
        if (side > 0) _o.makeTranslation(0, 0, z); else _o.makeRotationY(Math.PI).setPosition(0, 0, z);
        put('leaf', _o.premultiply(_m), t.fade);
      }
      if (car.kind !== 'loco' && car.kind !== 'cab') return;
      const lead = (car.kind === 'loco') === (route.away > 0); // the locomotive leads away from New York
      LAMPS[car.kind][lead ? 'head' : 'tail'].forEach(at => {
        const k = discs.count++, colour = lead ? WHITE : RED;
        _o.identity(); if (car.kind === 'cab') _o.makeRotationY(Math.PI);
        discs.setMatrixAt(k, _o.setPosition(at[0], at[1], at[2]).premultiply(_m)); discs.setColorAt(k, colour);
        _v.set(at[0], at[1], at[2] + Math.sign(at[2]) * 0.1).applyMatrix4(_m).toArray(glowGeo.attributes.position.array, k * 3);
        _c.copy(colour).multiplyScalar((at[3] ?? 1) * (lead ? 0.25 + 0.75 * uniforms.trainNight.value : 0.1 + 0.4 * uniforms.trainNight.value) * t.fade).toArray(glowGeo.attributes.color.array, k * 3);
      });
    });
  }
  function draw(list) {
    for (const k in meshes) count[k] = 0;
    discs.count = 0;
    for (const t of list.slice(0, MAX_TRAINS)) place(t);
    for (const k in meshes) { const m = meshes[k]; m.count = count[k]; m.instanceMatrix.needsUpdate = m.geometry.attributes.live.needsUpdate = true; }
    discs.instanceMatrix.needsUpdate = discs.instanceColor.needsUpdate = true;
    glowGeo.setDrawRange(0, discs.count); glowGeo.attributes.position.needsUpdate = glowGeo.attributes.color.needsUpdate = true;
    group.visible = list.length > 0;
  }

  // ---- a standing train is solid: the walker meets its side, not the inside of an empty shell ----
  // kept by stop, not by run: a page that slept can wake with the same run at its next stop
  const solids = new Map(), boxGeo = new Map();
  function setSolids(list) {
    const standing = new Set(list.map(stopKey));
    for (const [key, boxes] of solids) if (!standing.has(key)) { for (const b of boxes) app.world.removeSolid(b); solids.delete(key); }
    for (const t of list) {
      const key = stopKey(t);
      if (!key || solids.has(key)) continue;
      const boxes = cars.map(car => {
        if (!boxGeo.has(car.length)) boxGeo.set(car.length, new THREE.BoxGeometry(BODY.half * 2, 3.9, car.length).translate(0, 2.4, 0));
        const b = new THREE.Mesh(boxGeo.get(car.length)); b.name = 'train_solid'; b.userData.train = true;
        matrixOf(carPose(tracks.routes[t.route], t.s, car, pose), b.matrix); b.matrixAutoUpdate = false;
        app.world.addSolid(b); return b;
      });
      solids.set(key, boxes);
    }
  }

  // ---- which trains can be seen ----
  const frustum = new THREE.Frustum(), sphere = new THREE.Sphere(new THREE.Vector3(), 14), _dir = new THREE.Vector3(), state = new Map(); // run -> { at, s, open, fade, hidden }
  /** Whether buildings or the ground hide the whole train: a look at the roof line of every car, with the collision that is built. */
  function hidden(t) {
    const eye = app.camera.position;
    return cars.every(car => {
      carPose(tracks.routes[t.route], t.s, car, pose); _dir.set(pose.x, pose.y + 3.4, pose.z).sub(eye);
      const far = _dir.length();
      if (far < 40) return false;
      const hit = app.world.raycast(eye, _dir.divideScalar(far), far - 3, { builtOnly: true });
      return hit && !hit.object.userData.train;
    });
  }
  /** Whether a train changed enough on screen since the last asked-for frame. */
  function wants(t, now) {
    let far = Infinity; // to the nearest car in the view
    for (const car of cars) {
      carPose(tracks.routes[t.route], t.s, car, pose); sphere.center.set(pose.x, pose.y + 2, pose.z);
      if (frustum.intersectsSphere(sphere)) far = Math.min(far, Math.max(8, app.camera.position.distanceTo(sphere.center) - sphere.radius));
    }
    if (far > REACH[app.world.profile === 'lite' ? 'lite' : 'full']) return false;
    let st = state.get(t.run); if (!st) state.set(t.run, st = { s: NaN, open: 0, fade: 0, at: -Infinity, hidden: false });
    const open = t.doors?.open ?? 0, px = Math.abs(t.s - st.s) / far * innerHeight / (2 * Math.tan(app.camera.fov * Math.PI / 360));
    if (px < 0.5 && Math.abs(open - st.open) < 0.04 && Math.abs(t.fade - st.fade) < 0.04) return false;
    if (now - st.at > HIDDEN_MS) { st.at = now; st.hidden = hidden(t); }
    if (st.hidden) return false;
    st.s = t.s; st.open = open; st.fade = t.fade;
    return true;
  }

  // ---- every frame, and nothing at all while the line is empty ----
  let guest = null, last = 0, settledAt = 0, shadowAt = 0, list = [], owed = false; // owed: a frame is wanted and app.redraw has not taken it yet
  function step(now) {
    beyond.visible = !app.away;
    if (app.away && !guest) { group.visible = false; return; }
    if (now < sleepUntil || app.covered) return;
    const lite = app.world.profile === 'lite';
    // the film moves the camera in every frame, and a train that moves in only some of them trembles
    if (!filmAt && !paceDue(now - last, FPS[app.batteryLow ? 'low' : lite ? 'lite' : 'full'])) return;
    last = now;
    const days = filmAt ? [{ plan: filmAt.plan, t: filmSecond(now) }]
      : serviceDays(clock()).map(({ date, t }) => { const d = dayPlan(date); settle(d.plan, t, d.lead, (now - settledAt) / 1000); return { ...d, t }; });
    settledAt = now;
    if (shown && !filmAt) { const t = shown.from + (now - shown.asked) / 1000; if (t < shown.run.t1) days.push({ plan: [shown.run], t }); else shown = null; }
    const before = list.length;
    list = days.flatMap(d => trainsOn(d.plan, d.t, d.lead));
    // reduced motion: a train shows only while it stands at a platform, or where the film holds it
    if (calm && !filmAt?.held) list = list.filter(t => t.at).map(t => ({ ...t, doors: t.doors && { ...t.doors, open: 1 } }));
    setSolids(list);
    if (!list.length) {
      if (before) { draw(list); state.clear(); app.look.invalidateShadows(); app.invalidate(); }
      sleepUntil = now + (calm ? 1000 : Math.min(SLEEP_MAX, ...days.map(d => nextStart(d.plan, d.t) * 1000)));
      return;
    }
    glow.material.size = (1.2 + 2.6 * uniforms.trainNight.value) * zoomOf(app.camera.fov); // as large in the scene through any lens
    draw(list); group.visible = true;
    frustum.setFromProjectionMatrix(_m.multiplyMatrices(app.camera.projectionMatrix, app.camera.matrixWorldInverse));
    if (list.length !== before) owed = true; // one came or went
    for (const t of list) if (wants(t, now)) owed = true;
    if (!owed) return;
    if (!lite && app.renderer.shadowMap.enabled && now - shadowAt > SHADOW_MS) {
      app.focus(_v);
      for (const t of list) { pointAt(tracks.routes[t.route], t.s, _a); if (Math.hypot(_a[0] - _v.x, _a[2] - _v.z) < SHADOW_M) { shadowAt = now; app.look.invalidateShadows(); break; } }
    }
    if (app.redraw()) owed = false;
  }
  /**
   * Another place in the campus's scene (away.js), with a line of its own (bloomfield.js): `routes` as parseTracks makes them,
   * `service`, its timetables, `stations`, as STATIONS, and `plan`, which makes a day's trains of one. visit(null): the campus again.
   */
  function visit(place) {
    for (const k of Object.keys(guest?.routes ?? {})) delete tracks.routes[k];
    if (line.beyond) { app.scene.remove(line.beyond); line.beyond.geometry.dispose(); }
    shown = null; guest = place; Object.assign(tracks.routes, guest?.routes); line = guest ? { ...guest, plans: new Map(), beyond: trackBeyond(guest.routes) } : home;
    list = []; draw(list); setSolids(list); state.clear(); last = sleepUntil = 0; app.invalidate(); tell();
  }
  const light = () => { uniforms.trainNight.value = app.sun ? duskLevel(app.sun.elevation) : 0; };
  app.on('sun', light); light();
  app.on('frame', ({ time }) => step(time));

  // ---- the menu: a train, at the station nearest to the visitor ----
  function tell() {
    const was = live, now = Date.now();
    live = readLive(answer, now); // it ages
    if (was && !live) sleepUntil = 0;
    app.emit('trains', {}); // the line at the platform (ride.js) follows
  }
  setClock(params.get('train') === 'now' ? NOW : params.get('trainclock') ?? (params.has('capture') ? NONE : null));
  setInterval(tell, 5000);
  // the relay is asked, unless ?live=0, while the clock is the real one and a train comes within the hour, or one came just now
  if (testMs === null && params.get('live') !== '0') followTrains({
    wanted: () => testMs === null && (list.some(t => t.run !== shown?.run) || [live, null].some(l => (nextTrain(line.service, clock(), l)?.wait ?? Infinity) <= SOON)), // null: a cancelled train counts too
    take: json => { if (testMs === null) setLive(json); },
  });
  /** Move the view to where the trains of a station of the line that runs are seen best. */
  function watch(stop) {
    const { position, target } = line.stations[stop];
    app.world.prioritize(target[0], target[2]);
    return app.flyTo({ position: new THREE.Vector3(...position), target: new THREE.Vector3(...target) }, { by: 'trains' });
  }
  /**
   * Trains in the menu: look at the station nearest to the visitor, with a train. It is that of the timetable when one stands
   * there or comes within WAIT_S; else one of the ordinary weekday rides in beside the timetable, stops, opens its doors and goes on.
   */
  async function show() {
    app.focus(_v);
    const far = ([, { target }]) => Math.hypot(target[0] - _v.x, target[2] - _v.z), [stop] = Object.entries(line.stations).reduce((a, b) => (far(b) < far(a) ? b : a));
    const comes = serviceDays(clock()).some(({ date, t }) => standsAt(dayPlan(date).plan, stop, t, WAIT_S)), now = performance.now();
    if (!comes && !(shown && standsAt([shown.run], stop, shown.from + (now - shown.asked) / 1000, RIDE_IN_S))) {
      const next = visitOf(weekday(), stop, calm ? 0 : RIDE_IN_S); shown = next && { ...next, asked: now }; sleepUntil = 0;
    }
    if (app.state.mode !== 'orbit') await app.setMode('orbit');
    return watch(stop);
  }

  return {
    clock, watch, show, plan, tracks, setLive, visit, warm, weekday,
    /** The words for the next train at a stop of the line that runs (service.js trainRow), for a walker on its platform. */
    next: stop => trainRow(line.service, clock(), live, stop),
    /** The stations of the line that runs, as STATIONS. */
    get stations() { return line.stations; },
    /** The timetable of a date ('2026-12-22') on the line that runs, null when no train stops here on it. */
    timetable: date => timetableOf(line.service, date),
    /** Set the test clock ('2026-12-22T17:07', or null for the real one), for tests and pictures. */
    setClock,
    /** The film's trains: those of `second` (after midnight, an ordinary weekday) and on, or held there, of the line that runs or of a `plan`; null gives the clock back. */
    film,
    /** The trains on the line now, as trains-math.js trainsOn gives them. */
    get now() { return list; },
  };
}

function glowTexture() {
  const t = canvasTexture(64, g => {
    const r = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(0.15, 'rgba(255,255,255,.55)'); r.addColorStop(0.45, 'rgba(255,255,255,.12)'); r.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = r; g.fillRect(0, 0, 64, 64);
  });
  t.colorSpace = 'srgb'; return t;
}
