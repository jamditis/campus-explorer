// The marker of where a route goes: a name and a distance that stand over the place itself in the view, seen through
// walls and trees, and wait at the side of the screen to turn to when the place is not in view. One element, moved with
// a transform on the frames that are drawn anyway (viewer/nav.js).
import * as THREE from 'three';
import { markerAt } from './nav-math.js';

const NEAR_M = 9;   // this near the marker goes: the door, the stairs, are in front of the walker
const UP_M = 3.2;   // over the ground
const NAME_PX = 54; // the name and the distance stand this high over the foot

export function createMarker(app) {
  const root = document.createElement('div'); root.className = 'nav-marker'; root.hidden = true; root.setAttribute('aria-hidden', 'true');
  root.innerHTML = '<span class="nav-marker-name"></span><span class="nav-marker-far"></span><i></i>';
  (document.getElementById('overlay') ?? document.body).append(root);
  const name = root.querySelector('.nav-marker-name'), far = root.querySelector('.nav-marker-far');
  const v = new THREE.Vector3(), ahead = new THREE.Vector3();
  let shown = '', room = { left: 28, right: 28 }, looked = -Infinity;
  /** How much of each side the open cards take: the search or the directions on the left, and what stands at the top with the small map under it. */
  function sides(w, h) {
    const now = performance.now(); if (now - looked < 500) return; looked = now;
    const box = sel => document.querySelector(sel)?.getBoundingClientRect(), onLeft = r => w > 700 && r?.height && r.left < 200 ? r.right + 28 : 28;
    const high = [...document.querySelectorAll('.out-top>:not([hidden]),.hud-map,.hud-map-close')].map(el => el.getBoundingClientRect()).filter(r => r.height && r.top < h / 2);
    const under = near => Math.max(120, ...high.filter(near).map(r => r.bottom + NAME_PX));
    room = { left: Math.max(onLeft(box('#top')), onLeft(box('.way'))), right: 28, topLeft: under(r => r.left < 200), topRight: under(r => r.right > w - 200) };
  }

  /** Stand at (x, y, z) with its name and how far it is; `metres` from the walker, over the ground. */
  function show(x, y, z, text, distance, metres) {
    const on = metres > NEAR_M; root.hidden = !on; if (!on) return;
    const { camera } = app, w = root.parentElement.clientWidth || innerWidth, h = root.parentElement.clientHeight || innerHeight;
    v.set(x, y + UP_M, z); camera.getWorldDirection(ahead);
    sides(w, h);
    const behind = ahead.dot(v.clone().sub(camera.position)) <= 0.1;
    v.project(camera);
    const at = markerAt(v.x, v.y, behind, w, h, room);
    root.style.transform = `translate(${at.x.toFixed(1)}px,${at.y.toFixed(1)}px)`;
    const key = `${text}|${distance}|${at.side}`; if (key === shown) return;
    shown = key; name.textContent = text; far.textContent = distance;
    root.classList.toggle('left', at.side < 0); root.classList.toggle('right', at.side > 0);
  }
  return { show, hide() { root.hidden = true; } };
}
