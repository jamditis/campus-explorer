// Pick a startup profile without identifying the device or sending hardware details anywhere.
const SOFTWARE_RENDERER = /swiftshader|llvmpipe|softpipe|software rasterizer|microsoft basic render driver|\bwarp\b/i;

/** Explicit profile and quality settings take priority over automatic defaults. */
export function startupProfile({ lite, phone, memory, cores, renderer, quality, saved }) {
  const memoryKnown = Number.isFinite(memory) && memory > 0;
  const constrained = (memoryKnown ? memory <= 4 : cores > 0 && cores <= 2)
    || SOFTWARE_RENDERER.test(renderer ?? '');
  const useLite = lite === null ? phone || constrained : lite !== '0';
  return { profile: useLite ? 'lite' : 'full', quality: quality || saved || (phone || useLite ? 'low' : 'medium') };
}

/** Read an optional local hint from the renderer already in use. */
export function softwareRendererHint(gl) {
  try {
    const info = gl.getExtension('WEBGL_debug_renderer_info');
    return (info && gl.getParameter(info.UNMASKED_RENDERER_WEBGL)) || gl.getParameter(gl.RENDERER) || '';
  } catch {
    return '';
  }
}
