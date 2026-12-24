// A small texture drawn once on a 2D canvas (the route chevrons, the lamp glow, the aviation-light dot). The
// canvas keeps its pixels in main memory (`willReadFrequently`): Chrome on a GPU rasterizes an ordinary 2D canvas
// on the GPU, and such a canvas can come up blank when WebGL uploads it, so the texture draws nothing (the route
// ribbon in Chrome on Direct3D 11). A few thousand pixels cost nothing to draw on the CPU.
import * as THREE from 'three';

/** A `size` x `size` canvas texture (or `size` x `height`); `draw(g)` paints it once with its 2D context. */
export function canvasTexture(size, draw, height = size) {
  const c = document.createElement('canvas'); c.width = size; c.height = height;
  draw(c.getContext('2d', { willReadFrequently: true }));
  return new THREE.CanvasTexture(c);
}
