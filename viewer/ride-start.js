// The train of the start, asked for ahead of the rest of the viewer: who chooses a place before that is in sees it run at once.
// viewer/ui.js finds it as window.campusRide and goes on with it; index.html tells of an early choice by the event 'campus-choice'.
import { createRide } from './ride-host.js';

if (document.documentElement.classList.contains('start')) {
  const ride = window.campusRide = createRide(null, { box: document.getElementById('load') }), go = () => ride.ready.then(ok => { if (ok) ride.play(); });
  if (window.campusAsked) go(); else addEventListener('campus-choice', go, { once: true });
}
