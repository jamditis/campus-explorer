// A WebGL2 context that draws nothing and counts what three.js sends: `sent.buffers` and `sent.pictures`, bytes, and every draw call. For the
// tests of what goes to the graphics chip and when. The constants are numbers of its own; a program has the attributes that its vertex shader uses and the pictures that either names.
/** The lines of a shader that its #ifdef and #if defined() leave in. */
function* lines(src) {
  const defs = new Set(), stack = [];
  const holds = e => { try { return !!eval(e.replace(/defined\s*\(?\s*(\w+)\s*\)?/g, (_, d) => String(defs.has(d))).replace(/\b(?!true\b|false\b)[A-Za-z_]\w*\b/g, '0')); } catch { return true; } };
  for (const line of src.split('\n').map(l => l.trim())) {
    const [, word, rest = ''] = /^#\s*(\w+)\s*(.*)$/.exec(line) ?? [];
    if (word === 'ifdef') stack.push(defs.has(rest)); else if (word === 'ifndef') stack.push(!defs.has(rest)); else if (word === 'if') stack.push(holds(rest));
    else if (word === 'else' || word === 'elif') stack.push(!stack.pop() && (word === 'else' || holds(rest))); else if (word === 'endif') stack.pop();
    else if (stack.every(Boolean)) { if (word === 'define') defs.add(rest.split(/\s/)[0]); else if (!word) yield line; }
  }
}

export function fakeGl() {
  const sent = { buffers: 0, pictures: 0, draws: [], programs: 0 }, numbers = {}, made = {}; let lost = false;
  const kinds = new Map(), names = { MAX_VERTEX_ATTRIBS: 16, MAX_TEXTURE_SIZE: 16384, MAX_SAMPLES: 4 };
  const constant = k => { if (!(k in numbers)) { numbers[k] = Object.keys(numbers).length + 1; kinds.set(numbers[k], k); } return numbers[k]; };
  const shapes = { int: 'INT', float: 'FLOAT', vec2: 'FLOAT_VEC2', vec3: 'FLOAT_VEC3', vec4: 'FLOAT_VEC4', mat4: 'FLOAT_MAT4' };
  const inputs = p => p.inputs ??= [...lines(p.vertex)].map(l => /^(?:attribute|in)\s+(?:\w+p\s+)?(\w+)\s+(\w+)\s*;/.exec(l)).filter(m => m && new RegExp(`\\b${m[2]}\\b`).test(p.vertex.split('void main')[1] ?? ''));
  const maps = p => p.maps ??= [...new Set([...lines(p.vertex), ...lines(p.fragment)].map(l => /^uniform\s+(?:\w+p\s+)?sampler2D\s+(\w+)\s*;/.exec(l)?.[1]).filter(Boolean))];
  const special = {
    getContextAttributes: () => ({ antialias: true, alpha: false }), getExtension: () => null, getSupportedExtensions: () => [], isContextLost: () => lost, getError: () => 0,
    getParameter: n => { const k = kinds.get(n); return k === 'VERSION' ? 'WebGL 2.0' : k === 'SHADING_LANGUAGE_VERSION' ? 'WebGL GLSL ES 3.00' : /SCISSOR_BOX|VIEWPORT/.test(k) ? [0, 0, 64, 64] : names[k] ?? 16; },
    getShaderPrecisionFormat: () => ({ precision: 23, rangeMin: 127, rangeMax: 127 }), createShader: type => ({ vertex: kinds.get(type) === 'VERTEX_SHADER' }),
    shaderSource: (s, text) => { s.text = text; }, attachShader: (p, s) => { p[s.vertex ? 'vertex' : 'fragment'] = s.text; }, linkProgram: () => { sent.programs++; },
    getProgramParameter: (p, k) => (kinds.get(k) === 'ACTIVE_ATTRIBUTES' ? inputs(p).length : kinds.get(k) === 'ACTIVE_UNIFORMS' ? maps(p).length : true), getShaderParameter: () => true,
    getActiveAttrib: (p, i) => ({ name: inputs(p)[i][2], type: constant(shapes[inputs(p)[i][1]]), size: 1 }), getAttribLocation: (p, name) => { let at = 0; for (const [, type, n] of inputs(p)) { if (n === name) return at; at += type === 'mat4' ? 4 : 1; } return -1; },
    getActiveUniform: (p, i) => ({ name: maps(p)[i], type: 0x8b5e, size: 1 }), getProgramInfoLog: () => '', getShaderInfoLog: () => '', getUniformLocation: (p, name) => ({ name }), checkFramebufferStatus: () => constant('FRAMEBUFFER_COMPLETE'),
    bufferData: (_, data) => { sent.buffers += data.byteLength ?? 0; }, bufferSubData: (_, at, data, from = 0, n = data.length - from) => { sent.buffers += n * data.BYTES_PER_ELEMENT; },
    texSubImage2D: (...a) => { const im = a.at(-1); sent.pictures += im?.byteLength ?? (im?.width ?? 0) * (im?.height ?? 0) * 4; },
    drawElements: (_, count) => { sent.draws.push(count); }, drawElementsInstanced: (_, count, type, at, many) => { sent.draws.push(count * many); }, drawArrays: (_, at, count) => { sent.draws.push(count); },
  };
  const gl = new Proxy({}, { get: (_, k) => (typeof k !== 'string' ? undefined : /^[A-Z][A-Z0-9_]+$/.test(k) ? constant(k) : made[k] ??= special[k] ?? (/^create/.test(k) ? () => ({}) : () => undefined)) });
  const canvas = Object.assign(new EventTarget(), { width: 64, height: 64, style: {}, getContext: () => gl });
  return { gl, canvas, sent, lose() { lost = true; canvas.dispatchEvent(new Event('webglcontextlost')); }, back() { lost = false; canvas.dispatchEvent(new Event('webglcontextrestored')); } };
}
