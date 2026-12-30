// The page of preview.mjs: raw squares in the materials, the sky and the light of the viewer (look.js), without the campus,
// the app and the trees, with the props that a square lists. preview.mjs calls load(), then shoot() for each pose.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';

// pictures on their way: files, and those that a worker draws (viewer/aside.js). A picture that is not in yet is grey in the view.
let coming = 0, last = 0;
const count = n => { coming += n; last = performance.now(); };
const plainFetch = window.fetch.bind(window);
window.fetch = async (...a) => { count(1); try { const r = await plainFetch(...a), body = await r.clone().arrayBuffer(); return new Response(body, r); } finally { count(-1); } };
window.Worker = class extends Worker {
  constructor(...a) { super(...a); this.addEventListener('message', e => { if (e.data.id) count(-1); }); }
  postMessage(...a) { count(1); super.postMessage(...a); }
};
const quiet = () => new Promise(done => { const tick = () => (!coming && performance.now() - last > 400 ? done() : setTimeout(tick, 50)); tick(); });

const [{ createLook }, { sunPosition, zonedDate, zonedParts }, { CAMPUS, convergenceDeg }, { createProps }] = await Promise.all(['look.js', 'viewer/sun.js', 'viewer/geo.js', 'viewer/props.js'].map(f => import(`/${f}`)));
const canvas = document.getElementById('canvas');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true }); // as app.js
renderer.outputColorSpace = THREE.SRGBColorSpace;
const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(50, 1, 0.5, 33000), aim = new THREE.Vector3();
const look = createLook(renderer, scene, camera, () => { last = performance.now(); });
const moved = []; // who redraws when the camera moves
const props = createProps({ renderer, scene, camera, look, world: { profile: 'full' }, on: (type, f) => { if (type === 'camera') moved.push(f); }, invalidate() {} }); // of the squares that list some: whole ones, with place and origin (build.py)
const FOV = { orbit: 50, fly: 60, walk: 68 }, NEAR = { orbit: 0.5, fly: 0.3, walk: 0.1 }; // app.js

function daylight() { // app.js DEFAULT_TIME and setTime
  const date = zonedDate({ year: 2026, month: 9, day: 22, hour: 14, minute: 45 }), { azimuth, elevation } = sunPosition(date, CAMPUS.lat, CAMPUS.lon), { hour, minute } = zonedParts(date);
  const bearing = THREE.MathUtils.degToRad(azimuth - convergenceDeg(CAMPUS.lat, CAMPUS.lon)), el = THREE.MathUtils.degToRad(elevation);
  look.setSun(new THREE.Vector3(Math.sin(bearing) * Math.cos(el), Math.sin(el), -Math.cos(bearing) * Math.cos(el)), elevation, hour + minute / 60);
}
const jpeg = c => c.toDataURL('image/jpeg', 0.88).split(',')[1];

window.preview = {
  async load(urls) {
    look.setPaint([], ''); look.applyQuality('medium'); renderer.setSize(innerWidth, innerHeight, false); look.resize(); daylight();
    const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), roots = []; await props.load();
    for (const url of urls) {
      const { scene: root } = await loader.parseAsync(await (await fetch(url)).arrayBuffer(), '/');
      props.dress(root); root.updateMatrixWorld(true); look.decorate(root); scene.add(root); roots.push(root);
    }
    look.visit(roots); props.visit(roots); look.invalidateShadows();
    await quiet();
  },
  async shoot({ camera: at, target, mode = 'orbit', fov = FOV[mode] }, photos) {
    camera.position.set(...at); aim.set(...target); camera.fov = fov; camera.near = NEAR[mode]; camera.aspect = innerWidth / innerHeight;
    camera.updateProjectionMatrix(); camera.lookAt(aim); camera.updateMatrixWorld(); for (const f of moved) f();
    look.update(mode === 'orbit' ? aim : null, true); look.render();
    if (coming || performance.now() - last < 400) { await quiet(); look.update(mode === 'orbit' ? aim : null, true); look.render(); } // a material seen for the first time asked for its picture
    if (!photos.length) return jpeg(canvas);
    const pics = await Promise.all(photos.map(async url => createImageBitmap(await (await fetch(url)).blob())));
    const h = canvas.height, wide = pics.map(p => Math.round(p.width * h / p.height)), sheet = document.createElement('canvas');
    sheet.width = wide.reduce((a, b) => a + b + 6, canvas.width); sheet.height = h;
    const g = sheet.getContext('2d'); let x = 0;
    pics.forEach((p, i) => { g.drawImage(p, x, 0, wide[i], h); x += wide[i] + 6; });
    g.drawImage(canvas, x, 0); return jpeg(sheet);
  },
};
