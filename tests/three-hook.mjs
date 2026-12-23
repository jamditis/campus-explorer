// For node:module register(): the page's import map, for the tests of modules that draw.
const THREE = new URL('../vendor/three.module.js', import.meta.url).href;
export const resolve = (name, context, next) => (name === 'three' ? { url: THREE, shortCircuit: true } : next(name, context));
