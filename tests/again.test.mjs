import { test } from 'node:test';
import assert from 'node:assert/strict';
import { THREE } from './world-rig.mjs';
import { fakeGl } from './fake-gl.mjs';
const { createAgain } = await import('../viewer/again.js');

/** A mesh of `n` triangles: its draw is known by its corners. */
const mesh = (n, look = {}, z = -5) => {
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(9), 3)); g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(9), 3)); g.setIndex(new Array(n * 3).fill(0));
  const o = new THREE.Mesh(g, new THREE.MeshStandardMaterial(look)); o.position.z = z; return o;
};
function setup(...objects) {
  const f = fakeGl(), renderer = new THREE.WebGLRenderer({ canvas: f.canvas, context: f.gl }), scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(60, 1, 0.1, 100); scene.add(new THREE.DirectionalLight(), ...objects);
  const again = createAgain(renderer, scene), normals = new THREE.MeshNormalMaterial(), take = () => f.sent.draws.splice(0).map(c => c / 3).sort((a, b) => a - b);
  return { scene, again, first() { renderer.render(scene, camera); return take(); }, second(leave = () => false) { again.list(leave); again.scene.overrideMaterial = normals; renderer.render(again.scene, camera); again.done(); return take(); }, sent: f.sent };
}

test('drawn again is what is solid in the picture: no pane, no points, nothing hidden or behind the eye, and not what is left out', () => {
  const pane = mesh(2, { transparent: true }), hidden = mesh(3), behind = mesh(4, {}, 5), sky = mesh(5), dots = new THREE.Points(mesh(6).geometry, new THREE.PointsMaterial()); hidden.visible = false; dots.position.z = -5;
  const s = setup(mesh(1), pane, hidden, behind, sky, dots, mesh(7)); s.first(); assert.deepEqual(s.second(o => o === sky), [1, 7]);
});

test('what stands on a solid thing is drawn for itself: the pane on a wall not at all, the frame once', () => {
  const wall = mesh(1), kids = [mesh(2, { transparent: true }, 0), mesh(3, {}, 0)]; wall.add(...kids); const s = setup(wall); s.first(); assert.deepEqual(s.second(), [1, 3]); assert.deepEqual(wall.children, kids, 'and all is put back');
});

test('a thing of two materials is drawn whole and once', () => {
  const o = mesh(3); o.geometry.addGroup(0, 3, 0); o.geometry.addGroup(3, 6, 1); o.material = [o.material, new THREE.MeshStandardMaterial({ transparent: true })]; const s = setup(o); s.first(); assert.deepEqual(s.second(), [1, 2]);
});

test('what the shadow map hid after the list was made is drawn, and hidden again', () => {
  const page = mesh(1), s = setup(page); s.first(); page.visible = false; assert.deepEqual(s.second(), [1]); assert.equal(page.visible, false);
});

test('the scene itself is not touched: its materials ask for no other program after it', () => {
  const s = setup(mesh(1), mesh(2)); s.first(); s.second(); const { programs } = s.sent, { children } = s.scene; s.first(); s.second(); assert.equal(s.sent.programs, programs); assert.equal(s.scene.children, children); assert.equal(s.scene.children.length, 3);
});
