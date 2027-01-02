// The end of a trip that takes longer than its scenes (ride-film.js): pictures of the model at dusk, three of each
// place, each in one slow move (style.css), and short lines about the two places and this viewer (facts.json). The
// pictures and the lines change on the ends of their own CSS animations, each at its own pace, so there is no timer here.
import { ofRelease } from './fetching.js';

/** The lines for a trip toward `to` ('bloomfield' or 'montclair'), in an order drawn with `random`. `touch`: no keyboard hints. */
export function linesFor(facts, to, touch, random = Math.random) {
  const fit = facts.filter(f => (f.direction === 'any' || f.direction === `to-${to}`) && !(touch && f.needs === 'keyboard'));
  for (let i = fit.length - 1; i > 0; i--) { const k = Math.floor(random() * (i + 1)); [fit[i], fit[k]] = [fit[k], fit[i]]; }
  return fit.map(f => f.text);
}

/** The pictures of a trip toward `to`: those of the place first, then those of the other. */
export const picturesFor = to => [to, to === 'bloomfield' ? 'montclair' : 'bloomfield'].flatMap(p => [1, 2, 3].map(n => `./viewer/ending-${p}-${n}.webp`));

export function createStory() {
  const make = (tag, className) => { const e = document.createElement(tag); e.className = className; return e; };
  const box = make('div', 'ride-story'), line = make('p', 'ride-fact');
  let pictures = [], at = 0, next = null, shown = null, lines = [], said = 0, trip = 0, running = false; // running: from run() to clear()

  function fetched(k) {
    const img = make('img', 'ride-picture'); img.alt = ''; img.fetchPriority = 'high'; img.src = pictures[k % pictures.length];
    return img;
  }
  const loaded = img => !!img?.complete && img.naturalWidth > 0;
  /** `next` comes over the picture that shows, and the one after it is fetched. */
  function turn() {
    const old = shown, img = shown = next;
    box.append(img); void img.offsetWidth; img.classList.add('on');
    img.addEventListener('transitionend', () => old?.remove(), { once: true });
    img.addEventListener('animationiteration', () => { if (shown === img && loaded(next)) turn(); });
    next = fetched(++at);
  }
  function speak() { line.textContent = lines.length ? lines[said++ % lines.length] : ''; }
  line.addEventListener('animationiteration', speak);

  return {
    box,
    /** Before the files of a trip to `name` are asked for: its first picture, and the lines. */
    ahead(name) {
      const to = name.toLowerCase(), my = ++trip;
      pictures = picturesFor(to); at = 0; next = fetched(0); lines = []; said = 0;
      fetch(ofRelease('./viewer/facts.json')).then(r => r.json()).then(({ facts }) => { if (my !== trip) return; lines = linesFor(facts, to, matchMedia('(pointer: coarse)').matches); if (running) speak(); })
        .catch(e => console.warn(e)); // the pictures go on without the lines
    },
    /** The first picture, if it has come: resolves when it covers the view. Null when there is none to show. */
    show() {
      if (!loaded(next)) return null;
      const first = next;
      box.classList.add('on'); turn();
      return new Promise(r => first.addEventListener('transitionend', r, { once: true }));
    },
    /** The view is still now: the lines begin, and the pictures if they were not there for show(). */
    run() {
      box.classList.add('on'); running = true; speak(); box.append(line);
      const first = next;
      if (shown) return;
      if (loaded(first)) turn(); else first?.addEventListener('load', () => { if (running && next === first && !shown) turn(); }, { once: true });
    },
    /** It fades with the film's end; its pictures go when the next trip begins. */
    end() { box.classList.remove('on'); },
    /** Out of the page's sight: nothing moves any more. */
    clear() { running = false; box.replaceChildren?.(); shown = null; line.textContent = ''; }, // also a picture that was still fading out
  };
}
