// The look of window glass: the opaque panes with a lit room, a shop or a garage drawn in them (`glassInterior`), church windows, and real glass
// where rooms stand behind it, with the light in those rooms (`setInteriors`, `claim`). look.js dresses each material with these.
import * as THREE from 'three';
import { isClearGlass, isDarkGlass } from './cat.js';
import { inVolume, packVolumes, VOL_TEX_W, GLASS_GROW, SHELL_GRACE, ROOM_BLUE } from './rooms-math.js';
import { INWARD } from './window-math.js';

// indirect light inside a building with rooms (linear, warm white), before ambientFactor: see interiorLight()
const INTERIOR_LIGHT = 0.6;
// light in a rough interior (a volume made from a footprint, rooms.json `rough`): no sun (its shell's single-sided
// walls cast no shadow it can trust), the sky's share left deep inside and the metres in from its walls over which it
// falls to that, and the share of the electric light (see interiorLight)
const IN_DAY = 0.25, IN_FALL = 2.5, IN_LAMP = 0.5;

/** `CITY`: the uniform of look.js for the lights after dark. `parts`: viewer/parts.js. `items()`: the meshes that the culling asks after. `changed()`: the rooms are others. */
export function createGlass({ CITY, DULL, parts, items, changed }) {
  // Window glass of a building with no modelled interior: a solid, opaque pane, with nothing drawn behind it. A building
  // stays solid until its interior is built (fake rooms in perspective stood here before: they slid as one walked past).
  // `vol` (glass near a building with a real interior, see setInteriors): vertical glass inside a volume
  // grown by GLASS_GROW is real glass; 2 also draws it see-through (clear glazing), 1 keeps it opaque.
  // 3 (dark glazing) is see-through like 2 but darker; in a rough volume only from inside it: a rough
  // interior's shell lays its dark panes on its own wall (precast, stucco, brick a few cm behind), so from
  // outside the pane stays solid as it does on a building with no interior.
  const LIT = { value: 0.6 }; // the share of rooms with their light on (setSun)
  // What stands behind a pane, worked out for each corner of it from the room's dice (window-math.js roomLightsOf), so a
  // pixel has two edges and one mirrored ray to do. Everything lies in the pane itself: nothing shifts as one walks past.
  // vGi: across the room (-1 to 1), up it, where the blind ends, where the curtains begin. UNVERIFIED, set by eye.
  const PANE_ROOM = town => `
          bool giUp = abs(normalize(mat3(giM) * objectNormal).y) < 0.5, giOwn = giUp && room.w < 0.999; // an instanced pane has no room, only the dice of its place: nothing hangs in it, nor in a pane that lies flat, which has no light either
          bool giOpen = room.y > 0.998 && room.w < 0.999;
          vec2 giDice = room.xy; if (!giOwn) { vec3 giAt3 = floor(vec3(giM[3]) + 0.5); giDice = fract(sin(vec2(dot(giAt3, vec3(12.9898, 78.233, 37.719)), dot(giAt3, vec3(39.346, 11.135, 83.155)))) * vec2(43758.5453, 24634.6345)); }
          float giBits = (giDice.y * 255.0 + 0.5) / 64.0, giK = giOwn ? floor(giBits) : ${town ? '3.0' : '0.0'}, giD = fract(giBits);${town ? ' float giTrade = 0.0; if (abs(giK - 1.0) < 0.5) { giTrade = floor(giD * 4.0); giD = fract(giD * 4.0); } // what the shop sells (window-math.js TRADES)' : ''}
          bool giHome = giK < 0.5, giShop = ${town ? 'abs(giK - 1.0) < 0.5' : 'false'}, giWide = ${town ? 'false' : 'giK > 0.5'}, giNave = ${town ? 'giOwn && giK > 2.5 && giD < 0.36' : 'false'}, giEntry = ${town ? 'giOwn && giK > 2.5 && giD > 0.36 && giD < 0.5' : 'false'}; // the hall of a church, and an entrance (window-math.js NAVE, ENTRY)
          float giE = fract(giDice.x * 157.6 + giD * 7.3), giF = fract(giDice.x * 97.4 + giD * 19.7);
          float giPale = giHome ? ${town ? 'mix(PALE, 0.62, giCity)' : 'giD > 0.499 ? mix(PALE, 0.62, giCity) : 0.8 * PALE'} : giEntry ? 0.25 : giK < 2.5 && !giShop && !giWide ? 0.8 * PALE : 0.0, giQ = giE / max(giPale, 1e-3);
          vGi = vec4(giOwn ? room.w * 2.0 - 1.0 : 0.0, giOwn ? room.z : 0.7, 2.0, 2.0);
          if (giQ < 1.0) { if (${town ? '!giHome || giQ < 0.5' : 'true'}) vGi.z = mix(0.3, 0.8, giF); else if (giQ < 0.85) vGi.w = mix(0.45, 0.75, giF); else vGi.z = 0.04; }
          vGiTone = vec4(giShop || giEntry ? vec3(giE, giF, giD) : mix(vec3(0.5, 0.46, 0.38), vec3(0.42, 0.44, 0.46), giF) * (0.75 + 0.5 * giD), 0.07 * max(0.0, (giM * vec4(transformed, 1.0)).y - cameraPosition.y) + (giShop ? 0.3 : 0.0)); // a shop has its dice here; w: the higher the pane, the lower the roofs it mirrors, and a shop looks across the whole street
          bool giOn = giDice.x < (giShop ? 1.45 * giLit : giLit);
          float giDusk = min(1.0, 1.6 * giCity + giDull); // the lamps go on before it is dark, and show on a dull day
          float giFull = giEntry ? mix(0.04, 0.42, giDusk) * (0.7 + 0.6 * giE) : giShop ? mix(0.05, 0.5, giDusk) * ${town ? '(giTrade < 0.5 ? 0.6 + 0.6 * giD : giTrade < 2.5 ? 1.1 + 0.5 * giD : 0.7 + 0.5 * giD)' : '1.0'} : giHome ? giDusk * (0.18 + 0.5 * giD * giD) : giK < 2.5 ? mix(0.03, 0.24, giDusk) * (0.7 + 0.3 * giD) : giDusk * (giNave ? 0.15 : 0.2 + 0.16 * giD);
          vGiGlow.rgb = !giUp ? vec3(0.0) : giOn ? giFull * mix(vec3(1.0, 0.62, 0.3), vec3(1.0, 0.93, 0.82), giHome ? giF : giShop ? ${town ? '(giTrade < 0.5 ? 0.02 + 0.35 * giF : giTrade < 1.5 ? 0.95 : 0.4 + 0.5 * giF)' : '0.5'} : giNave ? 0.1 : giEntry ? 0.15 + 0.3 * giF : 0.85 + 0.15 * giF) * (giNave ? 1.15 - 0.7 * vGi.y : 0.55 + 0.45 * vGi.y) * (giHome ? 1.0 + 0.5 * vGi.x * (giE - 0.5) : 1.0) : vec3(0.010, 0.011, 0.014) * giCity;
          vGiGlow.a = giShop ? ${town ? '0.6 + 0.2 * giTrade' : '1.0'} : giEntry ? 0.4 : 0.0;${town ? '' : `
          // the campus: one window is an office or a student's room, each with its own light; a glass wall, a hall or a stair (giWide, none in a residence hall) is looked into (PANE_HALL), and one with its lamps off has some light from the corridor
          // (window-math.js USES has what a building is for: lamps of every strength and color in a residence hall, one even light in the offices, plain white on the stairs of a deck)
          bool giStudents = giHome && giD > 0.499, giDeck = giK > 2.5 && giD < 0.2; float giS = fract(2.0 * giD);
          if (giUp && (giOn || giWide)) vGiGlow.rgb = (giWide ? mix(0.04, 0.8, giDusk) * (0.6 + 0.4 * giD) * (giOn ? 1.0 : 0.12) : mix(0.03, giStudents ? 0.1 + 0.9 * giS * giS : 0.3 + 0.2 * giS, giDusk)) * (giDeck ? vec3(1.0, 0.99, 0.95) : mix(vec3(1.0, 0.66, 0.36), vec3(1.0, 0.9, 0.76), giWide ? 0.25 + 0.45 * giF : giStudents ? 0.9 * giF * giF : 0.6 + 0.4 * giF));
          if (giWide) { vec2 giN = normalize((mat3(giM) * normal).xz); vGi.x = dot((giM * vec4(transformed, 1.0)).xz, vec2(-giN.y, giN.x)); vGi.w = 1e6; vGiGlow.a = giDeck ? 0.8 : giK > 2.5 ? 1.0 : 1.4; } // vGi.x: metres along the wall; w: 0.8 the bare stairs of a deck, 1 a hall or a stair, which has no desks, 1.4 a glass wall`}          if (giOpen) { vGi = vec4(room.w * 255.0 / 127.0 - 1.0, room.z, room.x * ${INWARD.toFixed(1)}, 2.0); vGiGlow = vec4(vec3(giDusk), 2.0); }`;
  // An opening (window-math.js openingsOf): the way into a garage has no glass. vGi: across it (-1 to 1), up it, metres inward; its lamps are on day and night. What the model's box ends with, its back
  // wall, is looked through: the eye's way goes on to the floor, a wall or the ceiling of a garage DEEP metres longer. Daylight fades inward from the opening, so all of it takes the light that falls on
  // the opening itself. UNVERIFIED, by eye: nobody saw the inside.
  const PANE_OPENING = `
          const float DEEP = 16.0, LAMPS = 3.4;
          vec3 opPos = -vViewPosition, opX = dFdx(opPos), opY = dFdy(opPos), opUp = viewMatrix[1].xyz;
          bool opSide = abs(vGi.x) > 0.9999, opFlat = opSide || (vGi.y > 0.0001 && vGi.y < 0.9999);
          vec2 opA = vec2(dFdx(vGi.x), dFdy(vGi.x)), opB = opFlat ? vec2(dFdx(vGi.y), dFdy(vGi.y)) : vec2(dFdx(vGi.z), dFdy(vGi.z)); // two numbers that change on this face: what a metre of each is
          if (opFlat && opSide) opA = vec2(dFdx(vGi.z), dFdy(vGi.z));
          float opDet = opA.x * opB.y - opA.y * opB.x; opDet = abs(opDet) < 1e-12 ? 1e-12 : opDet;
          vec3 opS = (opX * opB.y - opY * opB.x) / opDet, opT = (opY * opA.x - opX * opA.y) / opDet, opIn = !opFlat ? normalize(opT) : opSide ? normalize(opS) : -normalize(vNormal);
          float opWide = opFlat && opSide ? 4.0 : clamp(length(opS), 0.5, 40.0), opHigh = opFlat ? clamp(length(opT), 1.0, 9.0) : 3.5; // half its width, its height
          vec3 opAt = vec3(vGi.x * opWide, vGi.y * opHigh, vGi.z);
          int opFace = !opFlat ? (vGi.y > 0.5 ? 2 : 0) : 1;
          if (opFlat && !opSide) {
            vec3 opE = normalize(opPos), opWay = vec3(dot(opE, normalize(opS)), dot(opE, opUp), max(dot(opE, opIn), 0.02)), opTo = vec3((opWay.x > 0.0 ? opWide : -opWide) - opAt.x, (opWay.y > 0.0 ? opHigh : 0.0) - opAt.y, DEEP) / (sign(opWay) * max(abs(opWay), 1e-4));
            float opGo = min(opTo.x, min(opTo.y, opTo.z)); opFace = opGo == opTo.y ? (opWay.y > 0.0 ? 2 : 0) : opGo == opTo.x ? 1 : 3; opAt += opWay * opGo;
          }
          vec2 opPx = min(vec2(fwidth(opAt.x), fwidth(opAt.z)), 1.5) + 1e-4;
          float opRows = max(1.0, floor(opWide / 3.2 + 0.5)), opRow = 2.0 * opWide / opRows, opBeside = (fract((opAt.x + opWide) / opRow) - 0.5) * opRow, opAlong = (fract(opAt.z / LAMPS) - 0.5) * LAMPS, opOver = opHigh - 0.1 - opAt.y;
          float opNear = 1.0 / (1.0 + opBeside * opBeside + opAlong * opAlong + opOver * opOver), opDay = 1.0 / (1.0 + 0.09 * opAt.z * opAt.z), opFar = exp(-0.07 * opAt.z);
          vec3 opHue = opFace == 0 ? vec3(0.3, 0.29, 0.275) : opFace == 2 ? vec3(0.34, 0.335, 0.32) : mix(vec3(0.24, 0.235, 0.22), vec3(0.42, 0.41, 0.385), step(1.1, opAt.y));
          float opLamp = opFace == 2 ? giBar(0.08 - abs(opBeside), opPx.x) * min(1.0, 0.16 / opPx.x) * giBar(0.62 - abs(opAlong), opPx.y) * min(1.0, 1.24 / opPx.y) : 0.0;
          diffuseColor.rgb = opHue * opDay * (opFace == 2 ? 0.45 : opFace == 0 ? 0.95 : 0.65); normal = opFace == 2 ? -opUp : -opIn; /* no sun on a ceiling */ metalnessFactor = 0.0;
          totalEmissiveRadiance += vec3(1.0, 0.95, 0.84) * opFar * (opHue * mix(0.3, 1.0, vGiGlow.g) * (opFace == 2 ? 0.1 : (opFace == 0 ? 2.2 : 1.0) * opNear + 0.04) + mix(0.45, 1.5, vGiGlow.g) * opLamp);`;
  // The room of a shop behind its glass, in metres as the opening above: the eye's way goes on to the back wall, the floor or the ceiling, and past a counter that stands in between, so all of it lies still as one
  // walks past. It has no side walls: panes beside each other look into one room. Each shop has its own depth, paint, lamps and light, and some are closed and have one lamp on at the back. UNVERIFIED, by eye.
  const PANE_RAY = `
            vec3 shE = normalize(-vViewPosition), shIn = -normalize(vNormal) * faceDirection, shSide = normalize(cross(shIn, giUpward)); shSide *= dot(vec2(dFdx(vGi.x), dFdy(vGi.x)), vec2(dot(giDx, shSide), dot(giDy, shSide))) > 0.0 ? -1.0 : 1.0; // vViewPosition runs from the surface to the eye
            vec2 shWay = vec2(dot(shE, shSide), dot(shE, giUpward)) / max(dot(shE, shIn), 0.06); // metres aside and up for each metre inward`; // the eye's way inward, in the pane's own metres
  // The entrance of a house or of a building that no sign names: a small room as wide as its glass, with four plain walls, a wooden or a stone floor, and one warm lamp under the ceiling. Nothing stands in it (the repository has no interiors of housing). UNVERIFIED, by eye.
  const PANE_ENTRY = `
            giMetres = clamp(giMetres, 0.5, 9.0); vec2 giP = vGi.xy * giMetres, giPx = giW * giMetres; giBlind = vec3(0.46, 0.44, 0.4); giCover *= step(1.7, giMetres.x); // no blind hangs in a door${PANE_RAY}
            vec3 enHalf = vec3(giMetres.x + 0.4, giMetres.y + 0.3, clamp(1.5 * giMetres.x, 2.4, 4.5)), enGo = vec3((enHalf.x - giP.x * sign(shWay.x)) / max(abs(shWay.x), 1e-4), (shWay.y > 0.0 ? enHalf.y - giP.y : giP.y) / max(abs(shWay.y), 1e-4), enHalf.z);
            float enEnd = min(enGo.x, min(enGo.y, enGo.z)); vec3 enAt = vec3(giP + shWay * enEnd, enEnd), enLamp = vec3(0.0, enHalf.y - 0.35, 0.5 * enHalf.z), enOff = enAt - enLamp, enRay = vec3(shWay, 1.0), enFrom = enLamp - vec3(giP, 0.0);
            bool enFlat = enEnd == enGo.y; float enPx = giPx.y * (1.0 + enEnd / max(length(vViewPosition), 0.5)), enNear = length(enFrom - enRay * clamp(dot(enFrom, enRay) / dot(enRay, enRay), 0.0, enEnd));
            vec3 enPaint = enFlat ? (shWay.y > 0.0 ? vec3(0.5, 0.48, 0.44) : vGiTone.r < 0.5 ? vec3(0.2, 0.125, 0.07) : vec3(0.24, 0.23, 0.21)) : mix(vGiTone.g < 0.5 ? vec3(0.5, 0.45, 0.36) : vGiTone.g < 0.8 ? vec3(0.44, 0.45, 0.42) : vec3(0.36, 0.4, 0.43), vec3(0.58, 0.56, 0.5), giBar(0.14 - enAt.y, enPx));
            giLamps = giBar(0.13 - enNear, 2.0 * enPx) * smoothstep(0.02, 0.05, vGiGlow.r) * (1.0 - giCover);
            giRoom = mix(enPaint * (enEnd == enGo.x ? 0.85 : 1.0) * (0.45 + 2.0 / (1.0 + 0.9 * dot(enOff, enOff))), vec3(0.6), giCover);`;
  const PANE_SHOP = `${PANE_RAY}
            float shDeep = 3.5 + 4.5 * vGiTone.b, shHigh = giMetres.y + 0.35, shFoot = giMetres.y > 2.7 ? 0.0 : -0.5, shEnd = shWay.y > 0.0 ? (shHigh - giP.y) / max(shWay.y, 1e-4) : (giP.y - shFoot) / max(-shWay.y, 1e-4), shGo = min(shDeep, shEnd);
            bool shEat = vGiGlow.a < 0.7, shCare = !shEat && vGiGlow.a < 0.9, shGoods = vGiGlow.a > 0.9 && vGiGlow.a < 1.1;
            // what stands in the middle: tables, each with a gap to the next, chairs by a counter, racks as high as a chest, or one long counter
            float shAt = (shEat ? 0.3 : 0.45) * shDeep, shCut = shEat ? 1.5 : shCare ? 1.3 : 2.4, shPlace = (giP.x + shWay.x * shAt) / shCut + vGiTone.r, shUp = giP.y + shWay.y * shAt - shFoot, shSlot = abs(fract(shPlace) - 0.5) * shCut;
            float shDesk = step(shAt, shGo) * (shEat ? step(shSlot, 0.42) * (step(abs(shUp - 0.74), 0.03) + step(shSlot, 0.04) * step(shUp, 0.74) + step(0.3, shSlot) * step(shUp, 0.9) * step(0.45, shUp)) : shCare ? step(shSlot, 0.3) * step(shUp, 1.15) : shGoods ? step(shSlot, 1.0) * step(shUp, 1.45) : step(shUp, 1.05)); shDesk = min(shDesk, 1.0); shGo = mix(shGo, shAt, shDesk);
            vec3 shP = vec3(giP + shWay * shGo, shGo); float shPx = giPx.y * (1.0 + shGo / max(length(vViewPosition), 0.5)), shOver = shHigh - shP.y;
            bool shBack = shEnd >= shDeep || shDesk > 0.5;
            vec3 shPaint = vGiTone.g < 0.4 ? vec3(0.5, 0.45, 0.36) : vGiTone.g < 0.6 ? vec3(0.3, 0.33, 0.27) : vGiTone.g < 0.8 ? vec3(0.34, 0.2, 0.13) : vec3(0.22, 0.26, 0.32), shWood = vec3(0.2, 0.125, 0.07);
            if (shCare) shPaint = mix(vec3(0.5, 0.5, 0.48), shPaint, 0.25);
            if (shDesk > 0.5) { shPaint = shCare ? vec3(0.06, 0.05, 0.05) : shWood * (0.7 + 0.6 * vGiTone.r);
              if (shGoods) { vec2 shBox = vec2(shP.x / 0.16, shUp / 0.36); float shOne = mix(fract(floor(shBox.x) * 0.755 + floor(shBox.y) * 0.569), 0.5, clamp(shPx / 0.1 - 0.4, 0.0, 1.0)); shPaint = mix(shWood * 0.5, shOne < 0.35 ? vec3(0.34, 0.07, 0.05) : shOne < 0.55 ? vec3(0.3, 0.25, 0.16) : shOne < 0.75 ? vec3(0.07, 0.15, 0.24) : vec3(0.42, 0.33, 0.1), step(fract(shBox.y), 0.78) * step(0.12, shUp)); } }
            else if (shBack) { // shelves on the wall, and what stands on them; a doorway to the back
              float shCell = shP.x / 0.22 + 17.0 * vGiTone.r, shRow = (shP.y - shFoot) / 0.42, shDice = fract(floor(shCell) * 0.755 + floor(shRow) * 0.569 + vGiTone.b), shFar = clamp(shPx / 0.12 - 0.4, 0.0, 1.0);
              float shShelf = (shGoods ? 1.0 : shEat ? step(0.72, fract(floor(shCell / 14.0) * 0.618 + vGiTone.b)) : 0.0) * step(1.0, shRow) * step(shRow, 5.0), shThing = mix(giBar(0.2 + 0.55 * shDice - fract(shRow), shPx / 0.42) * step(0.15, shDice), 0.4, shFar);
              vec3 shHue = mix(shDice < 0.5 ? vec3(0.19, 0.15, 0.11) * (0.5 + shDice) : shDice < 0.65 ? vec3(0.22, 0.07, 0.05) : shDice < 0.8 ? vec3(0.08, 0.13, 0.17) : vec3(0.36, 0.33, 0.27), vec3(0.19, 0.15, 0.12), shFar);
              shPaint = mix(shPaint, mix(shWood * 0.6, shHue, shThing), shShelf * 0.9); shPaint *= 1.0 - 0.85 * (1.0 - shShelf) * step(0.72, fract(floor(shCell / 14.0) * 0.755 + vGiTone.r)) * giBar(0.45 - abs(fract(shCell / 14.0) - 0.5) * 3.08, shPx) * giBar(2.05 - shP.y + shFoot, shPx);
              // mirrors over a counter, menu boards, or framed sheets
              float shHigh2 = shP.y - shFoot, shHang = abs(fract(shP.x / (shEat ? 1.25 : 1.3) + vGiTone.g) - 0.5) * 1.3, shPane = giBar((shEat ? 0.52 : shCare ? 0.34 : 0.26) - shHang, shPx) * (shGoods ? 0.0 : shEat ? giBar(0.36 - abs(shHigh2 - 2.2), shPx) : shCare ? giBar(0.55 - abs(shHigh2 - 1.55), shPx) : giBar(0.34 - abs(shHigh2 - 1.65), shPx) * step(0.4, fract(floor(shP.x / 1.3 + vGiTone.g) * 0.618 + vGiTone.r)));
              shPaint = mix(shPaint, shCare ? vec3(0.62, 0.66, 0.68) : shEat ? mix(vec3(0.035, 0.035, 0.03), vec3(0.5, 0.42, 0.28), 0.5 * step(0.55, fract(shHigh2 / 0.11)) * step(shHang, 0.42)) : vec3(0.6, 0.58, 0.52), shPane); if (shCare) shPaint = mix(shPaint, vec3(0.2, 0.17, 0.15), giBar(0.06 - abs(shHigh2 - 0.88), shPx));
            } else shPaint = shWay.y > 0.0 ? vec3(0.42, 0.4, 0.36) : mix(shWood, vec3(0.2, 0.19, 0.17), step(0.5, vGiTone.r)) * (0.85 + 0.3 * step(0.5, fract(shP.x / 0.6)) * (1.0 - clamp(shPx / 0.3, 0.0, 1.0)));
            // lamps in rows under the ceiling, the light under each, and the dark between and behind them
            float shStep = 1.8 + 1.4 * vGiTone.r; vec2 shLamp = (fract(vec2(shP.x, shP.z - 0.4) / shStep) - 0.5) * shStep; bool shShut = vGiTone.g > 0.72 && vGiTone.r > (shEat ? 0.7 : 0.35); // one in six or so is closed
            float shNear = shShut ? exp(-0.9 * (shDeep - shP.z)) : 0.3 + 1.1 / (1.0 + (shBack ? shLamp.x * shLamp.x : dot(shLamp, shLamp)) + 0.6 * shOver * shOver);
            giLamps = !shShut && !shBack && shWay.y > 0.0 ? giBar(0.11 - length(shLamp), 2.0 * shPx) * smoothstep(0.02, 0.03, vGiGlow.g) * min(1.0, 0.03 / (shPx * shPx)) : 0.0;
            giRoom = shPaint * 1.9 * shNear * exp(-0.05 * shP.z) * (shShut ? 0.5 : 1.0);`;
  // A glass wall, a hall or a stair of the campus: the eye's way goes on to the back wall, the floor or the ceiling as in a shop, and past desks and seats in between. Lamps in rows along the whole wall, so panes beside
  // each other look into one space. One window by itself, and all glass of a residence hall, may be a student's room: no room is drawn there (the repository has no interiors of housing), only light that is strongest near a lamp. UNVERIFIED, by eye.
  const PANE_HALL = `
          if (vGiGlow.a > 0.5) {
            vec3 haE = normalize(-vViewPosition), haIn = -normalize(vNormal) * faceDirection, haSide = normalize(cross(vNormal, giUpward));
            vec2 haWay = vec2(dot(haE, haSide), dot(haE, giUpward)) / max(dot(haE, haIn), 0.06);
            float haHigh = clamp(length(giRise) / max(length(vec2(dFdx(vGi.y), dFdy(vGi.y))), 1e-6), 2.4, 9.0), haDeep = mix(6.5, 11.0, smoothstep(4.0, 7.0, haHigh)), haEnd = (haWay.y > 0.0 ? 1.0 - vGi.y : vGi.y) * haHigh / max(abs(haWay.y), 1e-4);
            float haAt = 0.4 * haDeep, haSeat = floor((vGi.x + haWay.x * haAt) / 1.7), haDesk = step(1.2, vGiGlow.a) * step(haAt, haEnd) * step(0.45, fract(haSeat * 0.618)) * giBar(0.72 + 0.35 * fract(haSeat * 0.755) - vGi.y * haHigh - haWay.y * haAt, giW.x * (1.0 + haAt / max(length(vViewPosition), 0.5))), haGo = mix(min(haDeep, haEnd), haAt, haDesk);
            vec3 haP = vec3(vGi.x + haWay.x * haGo, vGi.y * haHigh + haWay.y * haGo, haGo); float haPx = giW.x * (1.0 + haGo / max(length(vViewPosition), 0.5)), haOver = haHigh - haP.y, haDoor = haP.x / 4.6;
            bool haBack = haEnd >= haDeep || haDesk > 0.5; vec2 haLamp = (fract(vec2(haP.x / 2.4, (haP.z - 0.3) / 3.0)) - 0.5) * vec2(2.4, 3.0);
            vec3 haPaint = vGiGlow.a < 0.9 ? vec3(haBack ? 0.55 : 0.45) : haDesk > 0.5 ? vec3(0.2, 0.15, 0.11) : !haBack ? (haWay.y > 0.0 ? vec3(0.4, 0.39, 0.36) : vec3(0.2, 0.17, 0.14)) : mix(vec3(0.5, 0.46, 0.39), vec3(0.17, 0.11, 0.08), step(0.45, fract(floor(haDoor) * 0.618)) * giBar(0.5 - abs(fract(haDoor) - 0.5) * 4.6, haPx) * giBar(2.1 - haP.y, haPx));
            float haNear = 0.3 + 1.2 / (1.0 + (haBack ? haLamp.x * haLamp.x : dot(haLamp, haLamp)) + 0.45 * haOver * haOver);
            giLamps = !haBack && haWay.y > 0.0 ? giBar(0.3 - abs(haLamp.x), haPx) * giBar(0.6 - abs(haLamp.y), 2.0 * haPx) * min(1.0, 0.6 / haPx) * smoothstep(0.06, 0.15, vGiGlow.g) * (1.0 - giCover) : 0.0;
            giRoom = mix(haPaint * 1.9 * haNear * exp(-0.04 * haP.z), vec3(0.6), giCover);
          } else { vec2 giOff = vec2(vGi.x - 1.4 * fract(vGiTone.r * 37.0) + 0.7, 1.1 - vGi.y); giRoom = vec3(mix(0.4 + 1.1 / (1.0 + 3.0 * dot(giOff, giOff)), 0.8, 0.6 * giCover)); }`;
  const PANE_LOOK = town => `
          vec2 giW = fwidth(vGi.xy) + 1e-4, giEdge = clamp((vec2(vGi.y, abs(vGi.x)) - vGi.zw) / giW.yx + 0.5, 0.0, 1.0);
          float giCover = max(giEdge.x, giEdge.y);
          // a shop, in metres from the middle and the foot of its glass: a low table (higher where the glass is so high that it begins at the floor) with boxes, bottles and stacks of 15 to 45 cm, a sheet of paper on some panes,
          // and a few lamps under the ceiling; where a thing is narrower than a pixel, the mean of them
          vec3 giDx = dFdx(vViewPosition), giDy = dFdy(vViewPosition), giUpward = viewMatrix[1].xyz;
          vec2 giRise = vec2(dot(giDx, giUpward), dot(giDy, giUpward)), giAlong = vec2(length(giDx - giRise.x * giUpward), length(giDy - giRise.y * giUpward));
          float giGoods = 0.0, giSign = 0.0, giLamps = 0.0; vec3 giBlind = vGiTone.rgb, giHue = vec3(0.0), giNeon = vec3(0.0), giRoom = vec3(1.0);${town ? `
          vec2 giMetres = vec2(length(giAlong) / max(length(vec2(dFdx(vGi.x), dFdy(vGi.x))), 1e-6), length(giRise) / max(length(vec2(dFdx(vGi.y), dFdy(vGi.y))), 1e-6));
          if (vGiGlow.a > 0.5) {
            giMetres = clamp(giMetres, 0.5, 9.0); vec2 giP = vGi.xy * giMetres, giPx = giW * giMetres;
            float giCell = giP.x / 0.3 + 31.0 * vGiTone.r, giPane = floor(giCell / 4.0), giFar = clamp(giPx.x / 0.15 - 0.5, 0.0, 1.0);
            float giAny = fract(giPane * 0.618 + vGiTone.g), giOne = mix(fract(floor(giCell) * 0.755 + vGiTone.b), 0.5, giFar), giTwo = fract(giOne * 13.7), giAside = mix(abs(fract(giCell) - 0.5) * 0.3, 0.07, giFar);
            float giUpon = giP.y - (0.3 + 0.4 * vGiTone.b + (giMetres.y > 2.7 ? 0.2 : 0.0)); if (giAny > 0.7 && giUpon > 0.56) { giUpon -= 0.6; giOne = fract(giOne + 0.37); giTwo = fract(giOne * 13.7); } // some have a shelf over the table
            float giTall = giOne > 0.72 ? 0.3 : 0.15 + 0.3 * giTwo;
            float giWide = giOne > 0.72 ? (giUpon > 0.2 ? 0.014 : 0.04) : giOne < 0.17 ? -1.0 : 0.06 + 0.085 * fract(giOne * 5.3); // a bottle, a gap, a box
            float giLaid = giOne > 0.5 && giOne < 0.72 ? 1.0 - 0.6 * (1.0 - giFar) * giBar(0.008 - abs(fract(giUpon / 0.09) - 0.5) * 0.09, giPx.y) : 1.0; // a stack
            giGoods = step(vGiGlow.a > 0.9 && vGiGlow.a < 1.1 ? 0.3 : vGiGlow.a < 0.7 ? 0.85 : 0.93, giAny) * max(giBar(giWide - giAside, giPx.x) * giBar(giTall - giUpon, giPx.y) * giBar(giUpon, giPx.y) * giLaid, giBar(0.02 - abs(giUpon + 0.02), giPx.y));
            giSign = step(0.8, fract(giAny * 7.3)) * giBar(0.15 - abs(fract(giCell / 4.0) - 0.5) * 1.2, giPx.x) * giBar(0.21 - abs(giP.y - 1.25), giPx.y);
${PANE_SHOP}
            if (!shShut && !shCare && vGiGlow.a < 1.1 && vGiTone.r < 0.65) { // the lit sign of an open shop, once in its glass: a blue oval round red letters
              vec2 neAt = giP - vec2((vGiTone.b - 0.5) * giMetres.x, min(1.75, 0.72 * giMetres.y)); float neRound = length(neAt / vec2(0.34, 0.19)), neSoft = giPx.x / 0.2;
              giNeon = smoothstep(0.02, 0.05, vGiGlow.g) * (vec3(0.12, 0.35, 1.6) * giBar(0.09 - abs(neRound - 1.0), neSoft) + vec3(1.9, 0.12, 0.07) * giBar(0.2 - abs(neAt.x), giPx.x) * giBar(0.065 - abs(neAt.y), giPx.y) * mix(step(abs(fract(neAt.x / 0.1) - 0.5), 0.36), 0.72, clamp(giPx.x / 0.04 - 0.3, 0.0, 1.0)));
            }
            giHue = giUpon < 0.0 ? vec3(0.2, 0.14, 0.09) : giTwo < 0.4 ? vec3(0.12, 0.1, 0.085) * (0.6 + 2.5 * giTwo) : giTwo < 0.55 ? vec3(0.32, 0.06, 0.045) : giTwo < 0.7 ? vec3(0.06, 0.12, 0.22) : giTwo < 0.83 ? vec3(0.36, 0.26, 0.11) : vec3(0.5, 0.48, 0.43);
          } else if (vGiGlow.a > 0.3) {${PANE_ENTRY}
          }` : PANE_HALL}`;
  // The mirrored ray meets a street: the road low down, fronts of uneven height, and over them the sky of the hour and the
  // weather as the scene's own sky light has it (the fronts are nobody's, UNVERIFIED).
  const PANE_MIRROR = (road, roof) => THREE.ShaderChunk.lights_fragment_maps.replace('radiance += getIBLRadiance( geometryViewDir, geometryNormal, material.roughness );', `
          vec3 giR = inverseTransformDirection(reflect(-geometryViewDir, geometryNormal), viewMatrix);
          radiance += textureCubeUV(envMap, envMapRotation * giR, material.roughness).rgb * envMapIntensity;
          if (!giIn) {
            float giS = 5.0 * giR.x / (abs(giR.x) + abs(giR.z)), giSw = min(fwidth(giS), 0.5) + 1e-4, giRw = fwidth(giR.y) + 0.004, giC = floor(giS) + (giR.z > 0.0 ? 11.0 : 0.0), giT = mix(fract(giC * 0.618), fract(giC * 0.618 + 0.618), giBar(fract(giS) - 1.0 + 0.5 * giSw, giSw)), giTop = (${roof} + 0.25 * giT - vGiTone.w) * 1.6 * saturate(dot(geometryNormal, geometryViewDir)); // along the street the fronts are far away and low
            radiance = mix(iblIrradiance * RECIPROCAL_PI * mix(vec3(${road}), vec3(1.15, 1.0, 0.82) * (0.7 + 0.8 * giT), giBar(giR.y + 0.01, giRw)), radiance * MIRROR, giBar(giR.y - giTop, giRw));
          }`);
  function glassInterior(m, vol = 0) {
    const town = m.name === 'window' || m.name === 'opening';
    m.userData.gi = true;
    m.onBeforeCompile = sh => {
      if (vol) Object.assign(sh.uniforms, giUniforms);
      sh.uniforms.giCity = CITY; sh.uniforms.giLit = LIT; sh.uniforms.giDull = DULL;
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', `#include <common>\n${vol ? 'varying vec3 vGiPos; varying vec3 vGiNrm;' : ''} attribute vec4 room; varying vec4 vGi; varying vec4 vGiTone; varying vec4 vGiGlow; uniform float giCity; uniform float giLit; uniform float giDull;\nconst float PALE = 0.34; // the share of homes with something pale behind the glass by day`)
        // no two panes hang quite alike, and old glass is not flat: each mirrors its own piece of the sky
        .replace('#include <beginnormal_vertex>', `#include <beginnormal_vertex>
          if (room.w < 0.999) objectNormal = normalize(objectNormal + 0.03 * (fract(room.y * vec3(91.7, 57.3, 33.1)) - 0.5) + vec3(-objectNormal.z * (room.w - 0.5), room.z - 0.5, objectNormal.x * (room.w - 0.5)) * 0.03);`)
        .replace('#include <begin_vertex>', `#include <begin_vertex>
          #ifdef USE_INSTANCING
            mat4 giM = modelMatrix * instanceMatrix;
          #else
            mat4 giM = modelMatrix;
          #endif${vol ? `
          vGiPos = (giM * vec4(transformed, 1.0)).xyz; vGiNrm = normalize(mat3(giM) * objectNormal);` : ''}${PANE_ROOM(town)}`);
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', `#include <common>
          ${vol ? 'varying vec3 vGiPos; varying vec3 vGiNrm;' : ''} varying vec4 vGi; varying vec4 vGiTone; varying vec4 vGiGlow;
          const float MIRROR = 1.5, FACE = 0.13;
          bool giIn = false; float giFres = 0.0;
          float giBar(float inside, float pixel) { return clamp(inside / pixel + 0.5, 0.0, 1.0); } // an edge as soft as a pixel is wide
          ${vol ? `${GI_GLSL}
          // inside volume v's ring (or within GROW of it) and its height range (grown too): rooms-math inVolume
          bool giVol(int v, vec3 p) {
            const float GROW = ${GLASS_GROW.toFixed(2)};
            vec4 b = giAt(v), bx = giAt(${VOL_TEX_W} + v);
            if (p.y < b.z - GROW || p.y > b.w + GROW || p.x < bx.x || p.z < bx.y || p.x > bx.z || p.z > bx.w) return false;
            int s = ${3 * VOL_TEX_W} + int(b.x), n = int(b.y);
            bool odd = false; float d2 = 1e9;
            for (int i = 0; i < n; i++) {
              vec2 a = giAt(s + i).xy, c = giAt(s + (i + 1) % n).xy;
              if ((a.y > p.z) != (c.y > p.z) && p.x < a.x + (p.z - a.y) * (c.x - a.x) / (c.y - a.y)) odd = !odd;
              vec2 u = c - a; float t = clamp(dot(p.xz - a, u) / max(dot(u, u), 1e-9), 0.0, 1.0);
              vec2 e = p.xz - a - u * t; d2 = min(d2, dot(e, e));
            }
            return odd || d2 <= GROW * GROW;
          }
          bool giInside(vec3 p) {
            for (int v = 0; v < giN; v++) {
              if (!giVol(v, p)) continue;
              ${vol === 3 ? `// a rough volume's dark pane lies on the shell's own wall: looked through only from inside the volume
              if (giAt(${2 * VOL_TEX_W} + v).z > 0.5 && !giVol(v, cameraPosition)) continue;` : ''}
              return true;
            }
            return false;
          }` : ''}`)
        .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
          {
            ${vol ? 'giIn = abs(normalize(vGiNrm).y) < 0.5 && giInside(vGiPos);' : ''}
            ${vol >= 2 ? 'giFres = 0.04 + 0.96 * pow(1.0 - clamp(abs(dot(normalize(vGiPos - cameraPosition), normalize(vGiNrm))), 0.0, 1.0), 5.0);' : ''}
            ${town ? `if (vGiGlow.a > 1.5) {${PANE_OPENING}
            } else ` : ''}if (!giIn) {${PANE_LOOK(town)}
              diffuseColor.rgb = mix(mix(mix(vec3(0.024, 0.027, 0.031), giHue, giGoods), vec3(0.72, 0.7, 0.64), giSign), giBlind, giCover);
              totalEmissiveRadiance += vGiGlow.rgb * giRoom * mix((1.0 - 0.9 * giGoods) * (1.0 - 0.4 * giSign), 1.25, giCover) + vec3(1.5, 1.35, 1.1) * giLamps + giNeon;
              metalnessFactor = 0.0;
            }
          }`)
        .replace('#include <lights_physical_fragment>', '#include <lights_physical_fragment>\n          if (!giIn) material.specularColor = vec3(FACE); // two sheets of glass, each with two faces' + (town ? '\n          if (vGiGlow.a > 1.5) { material.specularColor = vec3(0.0); material.specularF90 = 0.0; }' : ''))
        .replace('#include <lights_fragment_maps>', PANE_MIRROR(...(town ? ['0.3', '0.3'] : ['0.9', '0.1'])) /* the campus: pale walks and lawns, and trees far off */);
      // real glass: mostly see-through face on, mostly reflection at grazing angles
      // vol 3: dark glazing, looked through but still dark
      if (vol >= 2) sh.fragmentShader = sh.fragmentShader.replace('#include <opaque_fragment>', `#include <opaque_fragment>
          if (giIn) gl_FragColor.a = mix(${vol === 3 ? '0.35' : '0.16'}, 0.92, giFres);`);
    };
    m.customProgramCacheKey = () => 'glass_interior' + (town ? '_town' : '') + (vol ? '_vol' + vol : '');
    m.needsUpdate = true;
  }

  /**
   * The windows of a church (tools/town/bloomfield/theatre.py, churchgreen.py): panes in lead that nobody looks through, as dark or as pale as the model says, each a little lighter or darker than the next. The sky
   * shines on them by day; after dark the lamps in the nave light them from within, weakest at the top, as long as people are up (LIT). The pale ones get their lead here: the model has none. UNVERIFIED, by eye.
   */
  function churchGlass(m) {
    m.userData.church = true; m.roughness = 0.25; m.metalness = 0; m.envMapIntensity = 0.9;
    m.onBeforeCompile = sh => {
      sh.uniforms.giCity = CITY; sh.uniforms.giLit = LIT;
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vChAt; varying vec3 vChNrm;')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\n  vChAt = (modelMatrix * vec4(position, 1.0)).xyz; vChNrm = mat3(modelMatrix) * normal;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vChAt; varying vec3 vChNrm; uniform float giCity, giLit;').replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
        {
          bool chPale = diffuseColor.g > 0.3; vec3 chN = normalize(vChNrm); vec2 chAt = vec2(dot(vChAt.xz, vec2(-chN.z, chN.x)), vChAt.y) / (chPale ? vec2(0.19, 0.25) : vec2(0.38, 0.48)), chPx = max(fwidth(chAt), 1e-4), chId = floor(chAt);
          float chFar = clamp(max(chPx.x, chPx.y) * 1.5 - 0.4, 0.0, 1.0), chOwn = mix(fract(sin(dot(chId, vec2(12.9898, 78.233))) * 43758.5453), 0.5, chFar);
          vec2 chIn = clamp((0.47 - abs(fract(chAt) - 0.5)) / chPx + 0.5, 0.0, 1.0); float chLead = chPale ? (1.0 - chFar) * (1.0 - chIn.x * chIn.y) : 0.0, chMost = max(max(diffuseColor.r, diffuseColor.g), max(diffuseColor.b, 0.01));
          vec3 chLamp = vec3(1.0, 0.68, 0.36) * (chPale ? vec3(0.15, 0.16, 0.14) : chMost > 0.03 ? 0.13 * pow(diffuseColor.rgb / chMost, vec3(0.7)) : vec3(0.08, 0.075, 0.062));
          diffuseColor.rgb *= chPale ? mix(0.55, 0.85, chOwn) * (1.0 - 0.7 * chLead) * (1.0 - 0.5 * giCity) : 0.7 + 0.6 * chOwn;
          totalEmissiveRadiance += chLamp * ((0.65 + 0.7 * chOwn) * (1.0 - 0.85 * chLead) * giCity * smoothstep(0.3, 0.58, giLit));
        }`);
    };
    m.customProgramCacheKey = () => 'church_glass'; m.needsUpdate = true;
  }

  // --- buildings with a real interior (viewer/rooms.json volumes, see docs/VIEWER.md "Interiors") ---
  // Within INTERIOR_REACH of a volume, meshes whose centre lies in it (grown by GLASS_GROW) are not
  // screen-size culled; glass meshes that reach into it get a copy of their material that draws the part
  // inside it as real glass (decided per pixel, so a mesh the export joined across buildings works too).
  // All volumes go to the shaders in one float texture (rooms-math packVolumes): uniform arrays held only 4 volumes
  // and 64 ring points, and every volume past those lost its glass. Each volume is tested by its box first, so a
  // pixel pays the ring test only for the volume it may be in.
  const GI_GLSL = `uniform highp sampler2D giTex; uniform int giN;
          vec4 giAt(int i) { return texelFetch(giTex, ivec2(i % ${VOL_TEX_W}, i / ${VOL_TEX_W}), 0); }`;
  const giTexture = pack => {
    const t = new THREE.DataTexture(pack.data, pack.width, pack.height, THREE.RGBAFormat, THREE.FloatType);
    t.minFilter = t.magFilter = THREE.NearestFilter; t.needsUpdate = true; return t;
  };
  const giUniforms = {
    giTex: { value: giTexture(packVolumes([])) },
    giN: { value: 0 },
    inLight: { value: new THREE.Color(1, 0.95, 0.86).multiplyScalar(INTERIOR_LIGHT) },
  };
  let interiors = [];
  const decorated = new Set(), seeThroughs = new WeakMap(), clearUnits = new WeakMap(), lits = new WeakMap(), units = new WeakMap(), _gb = new THREE.Box3();
  /** Use these volumes ({ ring: [[x, z]], y0, y1 }, viewer metres) for the interior rule. */
  function setInteriors(volumes) {
    interiors = volumes.map(v => {
      const xs = v.ring.map(p => p[0]), zs = v.ring.map(p => p[1]), g = GLASS_GROW;
      return { ...v, box: new THREE.Box3(new THREE.Vector3(Math.min(...xs) - g, v.y0 - g, Math.min(...zs) - g), new THREE.Vector3(Math.max(...xs) + g, v.y1 + g, Math.max(...zs) + g)) };
    });
    const pack = packVolumes(interiors);
    giUniforms.giTex.value.dispose(); giUniforms.giTex.value = giTexture(pack); giUniforms.giN.value = pack.n;
    for (const root of decorated) { claim(root); parts?.again(root); }
    changed();
  }
  // `other`: the material is another model's, not the scripted build's whose rooms the volume is (sw_ tiles). In
  // another model's shell, dark glazing is looked through once rooms stand behind it: its dark pane behind a window
  // stood in for them.
  const scripted = root => /^sw_/.test(root.name); // the scripted build's tiles
  function seeThrough(m, other = false) {
    if (!m?.userData.gi || m.userData.giVol) return m;
    if (!seeThroughs.has(m)) {
      const name = m.name || '', clear = isClearGlass(name) || (other && isDarkGlass(name));
      const c = m.clone();
      c.userData.giVol = true;
      if (clear) { c.transparent = true; c.depthWrite = false; c.side = THREE.DoubleSide; c.forceSinglePass = true; }
      glassInterior(c, !clear ? 1 : isClearGlass(name) ? 2 : 3);
      seeThroughs.set(m, c);
    }
    return seeThroughs.get(m);
  }
  // Interior light: rooms get only sky and hemisphere light, so ceilings took the dark ground colour and walls
  // sat in shade. Every pixel inside a volume (interiorLit in rooms-math.js: inside the outline, more than the
  // volume's edge from it (its wall, so window reveals stay outside; ceilings go up to it), not the roof) gains an even warm-white indirect light, more on ceilings, less on floors
  // (ambientFactor). It is electric light: the same by day and by night, so after dark a building with rooms
  // reads as lit from inside. No light objects, no extra draws: a copy of each material of a mesh that reaches
  // into a volume, with the test in its shader.
  function interiorLight(m, from, unit = false) {
    // a cloned material does not keep its shader hook: chain the original's (textures, paint, water)
    const base = from.onBeforeCompile, key = from.customProgramCacheKey.call(from);
    m.onBeforeCompile = (sh, r) => {
      base.call(from, sh, r);
      Object.assign(sh.uniforms, giUniforms);
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', '#include <common>\nvarying vec3 vInPos; varying vec3 vInNrm;')
        .replace('#include <begin_vertex>', `#include <begin_vertex>
          vec4 inW = vec4(transformed, 1.0); vec3 inN = objectNormal;
          #ifdef USE_INSTANCING
            inW = instanceMatrix * inW; inN = mat3(instanceMatrix) * inN;
          #endif
          vInPos = (modelMatrix * inW).xyz; vInNrm = normalize(mat3(modelMatrix) * inN);`);
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', `#include <common>
          #define WX_IN
          float wxDepth = -2.0; // inDepthAt of this pixel once known (weather-glsl.js asks for it first)
          varying vec3 vInPos; varying vec3 vInNrm;
          ${GI_GLSL} uniform vec3 inLight;
          float inRough = 0.0; // set by inDepthAt: 1 inside a rough interior
          float inDepthAt(vec3 p, float ny) { // rooms-math interiorDepth: metres in from the rooms' edge, or -1
            for (int v = 0; v < giN; v++) {
              vec4 b = giAt(v), bx = giAt(${VOL_TEX_W} + v);
              if (p.y < b.z - 0.3 || p.y > b.w || (p.y > b.w - 0.5 && ny > -0.5) || p.x < bx.x || p.z < bx.y || p.x > bx.z || p.z > bx.w) continue;
              vec4 ce = giAt(${2 * VOL_TEX_W} + v); // ceiling, edge
              if (ny > 0.5 && p.y > ce.x + 0.5) continue;
              int s = ${3 * VOL_TEX_W} + int(b.x), n = int(b.y);
              bool odd = false; float d2 = 1e9;
              for (int i = 0; i < n; i++) {
                vec2 a = giAt(s + i).xy, c = giAt(s + (i + 1) % n).xy;
                if ((a.y > p.z) != (c.y > p.z) && p.x < a.x + (p.z - a.y) * (c.x - a.x) / (c.y - a.y)) odd = !odd;
                vec2 u = c - a; float t = clamp(dot(p.xz - a, u) / max(dot(u, u), 1e-9), 0.0, 1.0);
                vec2 e = p.xz - a - u * t; d2 = min(d2, dot(e, e));
              }
              if (odd && (ny < -0.5 || d2 > ce.y * ce.y)) { inRough = ce.z; return max(sqrt(d2) - ce.y, 0.0); }
            }
            return -1.0;
          }
          bool inShellAt(vec3 p, bool mark) { // rooms-math shellInside; mark: set inRough from the volume found
            for (int v = 0; v < giN; v++) {
              vec4 b = giAt(v), bx = giAt(${VOL_TEX_W} + v);
              float g = ${SHELL_GRACE.toFixed(2)};
              if (p.y < b.z - 0.3 || p.y > b.w || p.x < bx.x - g || p.z < bx.y - g || p.x > bx.z + g || p.z > bx.w + g) continue;
              int s = ${3 * VOL_TEX_W} + int(b.x), n = int(b.y);
              bool odd = false; float d2 = 1e9;
              for (int i = 0; i < n; i++) {
                vec2 a = giAt(s + i).xy, c = giAt(s + (i + 1) % n).xy;
                if ((a.y > p.z) != (c.y > p.z) && p.x < a.x + (p.z - a.y) * (c.x - a.x) / (c.y - a.y)) odd = !odd;
                vec2 u = c - a; float t = clamp(dot(p.xz - a, u) / max(dot(u, u), 1e-9), 0.0, 1.0);
                vec2 e = p.xz - a - u * t; d2 = min(d2, dot(e, e));
              }
              if (odd || d2 <= g * g) { if (mark) inRough = giAt(${2 * VOL_TEX_W} + v).z; return true; }
            }
            return false;
          }`)
        .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
          {
            vec3 Nw = normalize(vInNrm); if (!gl_FrontFacing) Nw = -Nw;
            float inD = wxDepth > -1.5 ? wxDepth : inDepthAt(vInPos, Nw.y);
            bool inLit = inD >= 0.0;
            // a single-sided shell seen from inside: no sun on it (it would show the outside's light and leaf
            // shadows through the wall), the interior light instead
            // from outside, a back face is a model's facade drawn the wrong way round and keeps the daylight; a window
            // unit's parts (instanced) are made to be seen through its glass, so they take it from outside too
            if (!gl_FrontFacing && inShellAt(vInPos, !inLit)${unit ? '' : ' && inShellAt(cameraPosition, false)'}) {
              reflectedLight.directDiffuse = vec3(0.0); reflectedLight.directSpecular = vec3(0.0); inLit = true;
            }
            if (inLit) {
              float lamp = 1.0;
              if (inRough > 0.5) {
                // a rough interior: no sun, and the sky's light falls off from its walls inward (the openings are in
                // the walls) to IN_DAY of it deep inside, so a doorway shows a room darker than the facade
                float day = mix(${IN_DAY.toFixed(2)}, 1.0, exp(-max(inD, 0.0) / ${IN_FALL.toFixed(1)}));
                reflectedLight.directDiffuse = vec3(0.0); reflectedLight.directSpecular = vec3(0.0);
                reflectedLight.indirectDiffuse *= day; lamp = ${IN_LAMP.toFixed(2)};
              }
              // rooms-math roomSky: under a ceiling the sky's light comes in by the windows and off the white walls: as strong, but
              // without most of its blue, which a floor, facing up, would take whole; a mirror shows the room too
              const vec3 lum = vec3(0.2126, 0.7152, 0.0722); vec3 own = max(material.diffuseColor, vec3(1e-3));
              vec3 sky = reflectedLight.indirectDiffuse / own;
              reflectedLight.indirectDiffuse = own * mix(vec3(dot(sky, lum)), sky, ${ROOM_BLUE.toFixed(2)});
              reflectedLight.indirectSpecular = mix(vec3(dot(reflectedLight.indirectSpecular, lum)), reflectedLight.indirectSpecular, ${ROOM_BLUE.toFixed(2)});
              reflectedLight.indirectDiffuse += material.diffuseColor * inLight * lamp * (Nw.y < -0.5 ? 1.0 : Nw.y > 0.5 ? 0.55 : 0.8);
            }
          }`);
    };
    m.customProgramCacheKey = () => key + (unit ? '_inU' : '_in');
    m.needsUpdate = true;
  }
  function litFor(m, unit = false) {
    if (!m?.isMeshStandardMaterial || m.userData.gi || m.userData.glass || m.userData.cat === 'glass' || m.userData.inLit || m.userData.leaf) return m;
    const k = unit ? units : lits;
    if (!k.has(m)) { const c = m.clone(); c.userData.inLit = true; interiorLight(c, m, unit); k.set(m, c); }
    return k.get(m);
  }
  function claim(root) {
    if (!interiors.length) return;
    for (const it of items()) if (it.root === root) it.vol = interiors.findIndex(v => inVolume(v, it.c.x, it.c.y, it.c.z, GLASS_GROW));
    root.traverse(o => {
      if (!o.isMesh || o.userData.interiorLit || o.userData.filler || o.userData.treeLod) return;
      const bb = o.isInstancedMesh ? (o.boundingBox ?? (o.computeBoundingBox(), o.boundingBox)) : (o.geometry.boundingBox ?? (o.geometry.computeBoundingBox(), o.geometry.boundingBox));
      _gb.copy(bb).applyMatrix4(o.matrixWorld);
      if (!interiors.some(v => v.box.intersectsBox(_gb))) return;
      o.userData.interiorLit = true;
      const unit = o.isInstancedMesh;
      o.material = Array.isArray(o.material) ? o.material.map(m => litFor(m, unit)) : litFor(o.material, unit);
    });
    // instanced window units (the carried-over north wing of the College of Communication and Media): their glass
    // is solid like any other window's (decorate). A unit set
    // whose box centre lies in a volume (grown by GLASS_GROW) gets clear glass: 22 % opacity, both sides, no shadow.
    root.traverse(o => {
      if (!o.isInstancedMesh || o.userData.interiorGlass || o.userData.treeLod) return;
      const mats = [].concat(o.material);
      const isGlass = m => (m?.userData.glass || m?.userData.cat === 'glass') && isClearGlass(m.name || '');
      if (!mats.some(isGlass)) return;
      const bb = o.boundingBox ?? (o.computeBoundingBox(), o.boundingBox);
      _gb.copy(bb).applyMatrix4(o.matrixWorld); const c = _gb.getCenter(new THREE.Vector3());
      if (!interiors.some(v => inVolume(v, c.x, c.y, c.z, GLASS_GROW))) return;
      const clear = m => {
        if (!isGlass(m)) return m;
        if (!clearUnits.has(m)) {
          const g = m.clone(); g.transparent = true; g.opacity = 0.22; g.depthWrite = false; g.side = THREE.DoubleSide; g.forceSinglePass = true;
          clearUnits.set(m, g);
        }
        return clearUnits.get(m);
      };
      o.material = Array.isArray(o.material) ? o.material.map(clear) : clear(o.material);
      o.userData.interiorGlass = true; o.castShadow = false;
    });
    root.traverse(o => {
      if (!o.isMesh || o.isInstancedMesh || o.userData.interiorGlass || ![].concat(o.material).some(m => m?.userData.gi)) return;
      if (!o.geometry.boundingBox) o.geometry.computeBoundingBox();
      _gb.copy(o.geometry.boundingBox).applyMatrix4(o.matrixWorld);
      if (!interiors.some(v => v.box.intersectsBox(_gb))) return;
      const other = !scripted(root);
      o.material = Array.isArray(o.material) ? o.material.map(m => seeThrough(m, other)) : seeThrough(o.material, other);
      o.userData.interiorGlass = true;
      o.castShadow = false; // sunlight comes in through the windows
    });
  }

  return { LIT, glassInterior, churchGlass, decorated, claim, setInteriors, giUniforms, volumes: () => interiors };
}
