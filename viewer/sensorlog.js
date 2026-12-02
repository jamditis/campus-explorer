// Sensor log for Follow me (#271), on only with ?sensors=1: the raw compass and GPS values while following, so a
// course correction can be designed from real readings. It stays in memory until the page closes or a new follow
// session starts; Save copies it to a file or the share sheet. The page itself sends nothing. Positions are model metres
// (x east, z = -grid north, viewer/geo.js), not latitude and longitude.

const ORIENT_MS = 100; // at most ten orientation records a second
const MAX = 60000;     // about an hour and a half at the full rate

const r1 = v => (typeof v === 'number' ? Math.round(v * 10) / 10 : null);

/** Returns null unless the page was opened with ?sensors=1. */
export function createSensorLog(box) {
  if (new URLSearchParams(location.search).get('sensors') !== '1') return null;
  const rows = [];
  let lastOrient = -Infinity, started = 0;
  const save = document.createElement('button');
  save.type = 'button'; save.className = 'follow-btn follow-save';
  // the second line is the full notice: a phone hides the follow button's note and title, never this button's text
  save.innerHTML = '<span></span><span class="follow-save-note">Records your position and compass readings, kept on this device until you close the page or follow again. Saving writes a file or opens the share sheet; the page sends nothing.</span>';
  const main = save.firstChild;
  box.append(save);
  let full = false; // rows reached MAX: later readings are not kept, and the label and the file say so
  // always shown with the flag, so the notice is on screen whenever the log can keep readings
  const show = () => {
    main.textContent = rows.length ? `Sensor log on: save ${rows.length} rows${full ? ' (full)' : ''}` : 'Sensor log on';
  };
  const push = row => { if (rows.length < MAX) rows.push(row); else full = true; show(); };
  show();
  const now = () => Math.round(performance.now() - started);

  save.onclick = async () => {
    if (!rows.length) return;
    const name = `sensors-${new Date().toISOString().slice(0, 19).replace(/[:T]/g, '-')}.json`;
    const file = new File([JSON.stringify({ ua: navigator.userAgent, truncated: full, rows })], name, { type: 'application/json' });
    // iOS: the share sheet saves to Files or AirDrops; elsewhere a download
    if (navigator.canShare?.({ files: [file] })) { try { await navigator.share({ files: [file] }); } catch { /* cancelled */ } return; }
    const a = document.createElement('a'); a.href = URL.createObjectURL(file); a.download = name; a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 10000);
  };

  return {
    /** A new follow session clears the last one's rows. */
    start() { rows.length = 0; full = false; started = performance.now(); lastOrient = -Infinity; show(); },
    stop: show,
    /** e: the orientation event; o: orientHeading's result or null; view: the compass's true heading, before the course check's correction. */
    orient(e, o, view, screenAngle) {
      const t = now();
      if (t - lastOrient < ORIENT_MS) return;
      lastOrient = t;
      push({ k: 'o', t, a: r1(e.alpha), b: r1(e.beta), g: r1(e.gamma), abs: !!e.absolute, wch: r1(e.webkitCompassHeading),
        wca: r1(e.webkitCompassAccuracy), scr: screenAngle, mag: r1(o?.magnetic), off: r1(o?.offset), view: r1(view) });
    },
    /** One fix in model metres; hd and sp: the GPS course (degrees from true north) and speed (m/s); cor: the course check's correction (degrees off the compass). */
    fix(c, x, z, ageMs, correction) {
      push({ k: 'f', t: now(), x: r1(x), z: r1(z), acc: r1(c.accuracy), hd: r1(c.heading), sp: r1(c.speed), cor: r1(correction),
        alt: r1(c.altitude), altAcc: r1(c.altitudeAccuracy), age: Math.round(ageMs) });
    },
  };
}
