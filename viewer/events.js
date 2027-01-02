// Pure. The events of the page (app.on, app.off, app.emit): each listener runs by itself. What one of them throws is said in
// the console and stops neither the listeners after it nor the one who emits, so a fault in one area leaves the others and the picture as they are.

/** `report(text, error)` tells of a fault, once for each listener and message: `frame` comes with every picture. */
export function createEvents(report = (text, e) => console.error(text, e)) {
  const listeners = new Map(), told = new WeakMap();
  function fault(type, fn, e) {
    const said = told.get(fn) ?? told.set(fn, new Set()).get(fn), words = `${type}: ${e?.message ?? e}`;
    if (!said.has(words)) { said.add(words); report(`a listener of "${type}" failed`, e); }
  }
  const off = (type, fn) => { listeners.get(type)?.delete(fn); };
  return {
    /** Returns what takes the listener off again. */
    on(type, fn) { (listeners.get(type) ?? listeners.set(type, new Set()).get(type)).add(fn); return () => off(type, fn); },
    off,
    emit(type, detail) { for (const fn of listeners.get(type) ?? []) try { fn(detail); } catch (e) { fault(type, fn, e); } },
  };
}
