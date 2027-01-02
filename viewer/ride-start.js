// The train of the start, asked for ahead of the rest of the viewer: who chooses a place before that is in sees it run at once.
// viewer/ui.js finds it as window.campusRide and goes on with it; index.html tells of an early choice by the event 'campus-choice'.
import { createRide } from './ride-host.js';

if (document.documentElement.classList.contains('start')) {
  const make = () => createRide(null, { box: document.getElementById('load') }); window.campusRide = make();
  // The first click can precede ui.js. Keep the stopped ride until the page takes it over.
  document.getElementById('load-skip').onclick = () => {
    window.campusRide?.end();
    document.getElementById('load-text').focus();
  };
  const go = () => {
    if (window.campusDay && window.campusRide.dark) { window.campusRide.end(); window.campusRide = make(); } // See it by day, before the choice
    const ride = window.campusRide; ride.ready.then(ok => { if (ok) ride.play(); });
  };
  if (window.campusAsked) go(); else addEventListener('campus-choice', go, { once: true });
}
