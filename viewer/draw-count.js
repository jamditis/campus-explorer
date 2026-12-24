/**
 * Triangles of one frame. three.js starts its counter anew at every pass, and on High the last pass is one triangle over
 * the whole screen: the count of a frame is the sum of its passes. `info`: the renderer's; `draw`: draws the frame. Pure.
 */
export function counted(info, draw) {
  const was = info.autoReset;
  info.autoReset = false; info.reset();
  try { draw(); return info.render.triangles; } finally { info.autoReset = was; }
}
