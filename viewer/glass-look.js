// The look of window glass: the opaque panes with a lit room, a shop or a garage drawn in them (`glassInterior`), church windows, and real glass
// where rooms stand behind it, with the light in those rooms (`setInteriors`, `claim`). look.js dresses each material with these.
import * as THREE from 'three';
import { isClearGlass, isDarkGlass } from './cat.js';
import { inVolume, packVolumes, VOL_TEX_W, GLASS_GROW, SHELL_GRACE, ROOM_BLUE } from './rooms-math.js';
import { INWARD } from './window-math.js';
import { ROWS, shopRows } from './shops-math.js';
import { drawShops, SHEET } from './shop-pictures.js';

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
  // The shops (shops-math.js): what the shader knows of each, and the sheet of pictures. The sheet is drawn when the first glass of a town is dressed, in a few milliseconds.
  const shops = { giShops: { value: null }, giShopSheet: { value: null } }, VARY = 'varying vec3 vShAt; varying vec3 vShEye; varying vec3 vShBox; varying vec3 vShFloor; varying vec4 vShKind;';
  function makeShops() {
    const rows = shopRows(), table = new THREE.DataTexture(rows, rows.length / 4 / ROWS, ROWS, THREE.RGBAFormat, THREE.FloatType); table.needsUpdate = true; shops.giShops.value = table;
    const sheet = new THREE.CanvasTexture(drawShops(document.createElement('canvas'))); sheet.colorSpace = THREE.SRGBColorSpace; sheet.premultiplyAlpha = true; sheet.flipY = false; sheet.minFilter = THREE.LinearMipmapLinearFilter; shops.giShopSheet.value = sheet;
  }
  const SHOP_PICTURE = `uniform sampler2D giShopSheet;
          // picture \`row\` of the shop's kind (0 the back wall, 1 what stands before it, 2 behind the glass) at \`at\`, metres from the left and from the floor, for a pixel of \`soft\` metres. A wall longer than a picture has it again, turned
          // round and without the back door, and every other shop has its door on the right.
          vec4 shPicture(vec2 at, float row, float soft) {
            if (at.y < 0.0 || at.y > ${(SHEET.high / SHEET.metre).toFixed(3)} || vShKind.x < 0.5) return vec4(0.0);
            float x = vShKind.y > 0.5 ? vShBox.x - at.x : at.x; if (x > 7.9) { float s = mod(x - 7.9, 13.0); x = 7.9 - min(s, 13.0 - s); }
            float lod = clamp(log2(soft * ${SHEET.metre.toFixed(1)}), 0.0, 4.0), rim = 0.5 * exp2(lod), kind = floor(vShKind.x + 0.5); vec2 cell = vec2(mod(kind, ${SHEET.across.toFixed(1)}), floor(kind / ${SHEET.across.toFixed(1)})) * ${SHEET.tile.toFixed(1)};
            vec2 p = cell + vec2(clamp(x * ${SHEET.metre.toFixed(1)}, rim, ${SHEET.tile.toFixed(1)} - rim), (row + 1.0) * ${SHEET.high.toFixed(1)} - clamp(at.y * ${SHEET.metre.toFixed(1)}, rim, ${SHEET.high.toFixed(1)} - rim));
            p = mix(p, floor(p) + clamp((fract(p) - 0.5) / clamp(soft * ${SHEET.metre.toFixed(1)}, 0.3, 1.0) + 0.5, 0.0, 1.0), step(lod, 0.0)); // seen from near, an edge stays an edge
            return textureLod(giShopSheet, p / vec2(textureSize(giShopSheet, 0)), lod);
          }`;
  const PANE_ROOM = town => `
          bool giUp = abs(normalize(mat3(giM) * objectNormal).y) < 0.5, giOwn = giUp && room.w < 0.999; // an instanced pane has no room, only the dice of its place: nothing hangs in it, nor in a pane that lies flat, which has no light either
          bool giOpen = room.y > 0.998 && room.w < 0.999;
          vec2 giDice = room.xy; if (!giOwn) { vec3 giAt3 = floor(vec3(giM[3]) + 0.5); giDice = fract(sin(vec2(dot(giAt3, vec3(12.9898, 78.233, 37.719)), dot(giAt3, vec3(39.346, 11.135, 83.155)))) * vec2(43758.5453, 24634.6345)); }
          float giBits = (giDice.y * 255.0 + 0.5) / 64.0, giK = giOwn ? floor(giBits) : ${town ? '3.0' : '0.0'}, giD = fract(giBits);
          bool giHome = giK < 0.5, giShop = ${town ? 'giOwn && abs(giK - 1.0) < 0.5' : 'false'}, giWide = ${town ? 'false' : 'giK > 0.5'}, giNave = ${town ? 'giOwn && giK > 2.5 && giD < 0.36' : 'false'}, giEntry = ${town ? 'giOwn && giK > 2.5 && giD > 0.36 && giD < 0.5' : 'false'}; // the hall of a church, and an entrance (window-math.js NAVE, ENTRY)
          float giE = fract(giDice.x * 157.6 + giD * 7.3), giF = fract(giDice.x * 97.4 + giD * 19.7);
          float giPale = giHome ? ${town ? 'mix(PALE, 0.62, giCity)' : 'giD > 0.499 ? mix(PALE, 0.62, giCity) : 0.8 * PALE'} : giEntry ? 0.25 : giK < 2.5 && !giShop && !giWide ? 0.8 * PALE : 0.0, giQ = giE / max(giPale, 1e-3);
          vGi = vec4(giOwn ? room.w * 2.0 - 1.0 : 0.0, giOwn ? room.z : 0.7, 2.0, 2.0);
          if (giQ < 1.0) { if (${town ? '!giHome || giQ < 0.5' : 'true'}) vGi.z = mix(0.3, 0.8, giF); else if (giQ < 0.85) vGi.w = mix(0.45, 0.75, giF); else vGi.z = 0.04; }
          vGiTone = vec4(giEntry ? vec3(giE, giF, giD) : mix(vec3(0.5, 0.46, 0.38), vec3(0.42, 0.44, 0.46), giF) * (0.75 + 0.5 * giD), 0.07 * max(0.0, (giM * vec4(transformed, 1.0)).y - cameraPosition.y) ); // w: the higher the pane, the lower the roofs it mirrors, and a shop looks across the whole street
          bool giOn = giDice.x < giLit;
          float giDusk = min(1.0, 1.6 * giCity + giDull); // the lamps go on before it is dark, and show on a dull day
          float giFull = giEntry ? mix(0.04, 0.42, giDusk) * (0.7 + 0.6 * giE)  : giHome ? giDusk * (0.18 + 0.5 * giD * giD) : giK < 2.5 ? mix(0.03, 0.24, giDusk) * (0.7 + 0.3 * giD) : giDusk * (giNave ? 0.15 : 0.2 + 0.16 * giD);
          vGiGlow.rgb = !giUp ? vec3(0.0) : giOn ? giFull * mix(vec3(1.0, 0.62, 0.3), vec3(1.0, 0.93, 0.82), giHome ? giF : giNave ? 0.1 : giEntry ? 0.15 + 0.3 * giF : 0.85 + 0.15 * giF) * (giNave ? 1.15 - 0.7 * vGi.y : 0.55 + 0.45 * vGi.y) * (giHome ? 1.0 + 0.5 * vGi.x * (giE - 0.5) : 1.0) : vec3(0.010, 0.011, 0.014) * giCity;
          vGiGlow.a = giEntry ? 0.4 : 0.0;${town ? `
          // a shop: the eye and the pane as its room has them, in metres from the corner at the left of the wall that one looks through: to the right, up and inward. The pixels find the rest (PANE_SHOP)
          vShAt = vShEye = vec3(0.0); vShBox = vec3(1.0); vShFloor = vec3(0.0); vShKind = vec4(0.0);
          if (giShop) {
            int shN = int(room.x * 255.0 + 0.5); vec4 shPut = texelFetch(giShops, ivec2(shN, 0), 0), shSize = texelFetch(giShops, ivec2(shN, 1), 0), shLook = texelFetch(giShops, ivec2(shN, 2), 0), shLight = texelFetch(giShops, ivec2(shN, 3), 0);
            vec3 shP = (giM * vec4(transformed, 1.0)).xyz, shFace = normalize(mat3(giM) * normal); vec2 shR = shPut.zw, shD = vec2(shR.y, -shR.x);
            vec2 shA = vec2(dot(shP.xz - shPut.xy, shR), dot(shP.xz - shPut.xy, shD)), shB = vec2(dot(cameraPosition.xz - shPut.xy, shR), dot(cameraPosition.xz - shPut.xy, shD)), shW = shSize.xy; float shTurn = dot(shFace.xz, shR);
            if (shTurn < -0.7) { shA = vec2(shW.y - shA.y, shA.x); shB = vec2(shW.y - shB.y, shB.x); shW = shW.yx; } else if (shTurn > 0.7) { shA = vec2(shA.y, shW.x - shA.x); shB = vec2(shB.y, shW.x - shB.x); shW = shW.yx; } // the glass round the corner
            else if (dot(shFace.xz, shD) > 0.7) { shA = shW - shA; shB = shW - shB; }
            vShAt = vec3(shA.x, shP.y - shSize.w, shA.y); vShEye = vec3(shB.x, cameraPosition.y - shSize.w, shB.y); vShBox = vec3(shW.x, shSize.z, shW.y); vShFloor = texelFetch(giShops, ivec2(shN, 5), 0).rgb;
            vShKind = vec4(shLook.x, shLook.z, abs(shTurn) < 0.7 ? shLook.w : -99.0, shLight.a);
            vGiTone.rgb = texelFetch(giShops, ivec2(shN, 4), 0).rgb; vGiTone.w += 0.3; vGiGlow = vec4(shLook.y < 1.45 * giLit ? mix(0.05, 0.5, giDusk) * shLight.rgb : vec3(0.010, 0.011, 0.014) * giCity, 1.0);
          }` : `
          // the campus: one window is an office or a student's room, each with its own light; a glass wall, a hall or a stair (giWide, none in a residence hall) is looked into (PANE_HALL), and one with its lamps off has some light from the corridor
          // (window-math.js USES has what a building is for: lamps of every strength and color in a residence hall, one even light in the offices, plain white on the stairs of a deck)
          bool giStudents = giHome && giD > 0.499, giDeck = giK > 2.5 && giD < 0.2; float giS = fract(2.0 * giD);
          if (giUp && (giOn || giWide)) vGiGlow.rgb = (giWide ? mix(0.04, 0.8, giDusk) * (0.6 + 0.4 * giD) * (giOn ? 1.0 : 0.12) : mix(0.03, giStudents ? 0.1 + 0.9 * giS * giS : 0.3 + 0.2 * giS, giDusk)) * (giDeck ? vec3(1.0, 0.99, 0.95) : mix(vec3(1.0, 0.66, 0.36), vec3(1.0, 0.9, 0.76), giWide ? 0.25 + 0.45 * giF : giStudents ? 0.9 * giF * giF : 0.6 + 0.4 * giF));
          if (giWide) { vec2 giN = normalize((mat3(giM) * normal).xz); vGi.x = dot((giM * vec4(transformed, 1.0)).xz, vec2(-giN.y, giN.x)); vGi.w = 1e6; vGiTone.r = room.w * 255.0 / 254.0; vGiGlow.a = giDeck ? 0.8 : giK > 2.5 ? 1.0 : 1.4; } // vGi.x: metres along the wall; tone.r: the share of the whole wall; w: 0.8 the bare stairs of a deck, 1 a hall or a stair, which has no desks, 1.4 a glass wall`}          if (giOpen) { vGi = vec4(room.w * 255.0 / 127.0 - 1.0, room.z, room.x * ${INWARD.toFixed(1)}, 2.0); vGiGlow = vec4(vec3(giDusk), 2.0); }`;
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
  // The way of the eye through a pane, in metres: aside and up for each metre inward. What stands behind the glass lies still as one walks past.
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
  // The room of a shop: one box for all its panes (shops-math.js), so each of them, also round a corner, shows the same walls, and the room ends where the shop ends. The eye's way goes on from the glass to the first
  // wall, the floor or the ceiling. On the back wall, and on two sheets that stand before it, hang the pictures of shop-pictures.js. They are blurred to the size of a pixel, so nothing breaks up at a slant.
  const PANE_SHOP = `
            vec3 shWay = vShAt - vShEye; float shFar = max(length(shWay), 0.3); shWay /= shFar; shWay.z = max(shWay.z, 0.03); shWay += 1e-4 * (step(0.0, shWay) * 2.0 - 1.0);
            vec3 shFrom = clamp(vShAt, vec3(0.01), vShBox - 0.01), shGo = (step(0.0, shWay) * vShBox - shFrom) / shWay; float shEnd = min(shGo.x, min(shGo.y, shGo.z)), shPx = sqrt(length(dFdx(vShAt)) * length(dFdy(vShAt))) + 1e-4;
            vec3 shP = shFrom + shWay * shEnd; float shSoft = shPx * (1.0 + shEnd / shFar), shTube = step(0.85, vGiGlow.b / max(vGiGlow.r, 1e-4));
            bool shBack = shEnd == shGo.z, shSide = !shBack && shEnd == shGo.x; vec3 shPaint;
            // lamps in rows under the ceiling, as many as the room has place for: round ones, or tubes where the light is white
            vec2 shRows = max(vec2(1.0), floor(vShBox.xz / vec2(2.3, 2.6) + 0.5)), shStep = vShBox.xz / shRows, shLamp = (fract(shP.xz / shStep) - 0.5) * shStep;
            if (shBack) { shPaint = vGiTone.rgb; vec4 shPic = shPicture(shP.xy, 0.0, shSoft); shPaint = shPaint * (1.0 - shPic.a) + shPic.rgb; }
            else if (shSide) { shPaint = vGiTone.rgb * 0.8; if (vShKind.w > 0.5) { vec4 shPic = shPicture(vec2(1.5 + shP.z, shP.y), 0.0, shSoft); shPaint = shPaint * (1.0 - shPic.a) + 0.8 * shPic.rgb; } }
            else shPaint = shWay.y > 0.0 ? vec3(0.44, 0.43, 0.4) : vShFloor;
            float shOver = vShBox.y - shP.y, shNear = 0.42 + 0.95 / (1.0 + (shBack || shSide ? 0.15 : 0.3) * dot(shLamp, shLamp) + 0.3 * shOver * shOver);
            giLamps = !shBack && !shSide && shWay.y > 0.0 ? mix(giBar(0.13 - length(shLamp), 2.0 * shSoft), giBar(0.08 - abs(shLamp.x), shSoft) * giBar(0.6 - abs(shLamp.y), 2.0 * shSoft), shTube) * min(1.0, 0.1 / shSoft) * smoothstep(0.02, 0.06, vGiGlow.r) : 0.0;
            vec3 shSee = shPaint * shNear * 1.5;
            for (int i = 1; i < 3; i++) { // the counter or the machines, then the tables
              float shAt = i == 1 ? min(0.68 * vShBox.z, 5.0) : min(0.3 * vShBox.z, 2.0), shT = (shAt - shFrom.z) / shWay.z; if (shT < 0.0 || shT > shEnd) continue;
              vec2 shQ = shFrom.xy + shWay.xy * shT; vec4 shPic = shPicture(shQ, float(i), shPx * (1.0 + shT / shFar)); shSee = shSee * (1.0 - shPic.a) + shPic.rgb * (i == 1 ? 1.45 : 1.25); giLamps *= 1.0 - shPic.a;
            }
            giRoom = shSee;
            vec2 neAt = vShAt.xy - vec2(vShKind.z, min(1.95, 0.72 * vShBox.y)), nePx = fwidth(vShAt.xy) + 1e-4; // the lit sign of an open shop, once in its glass: a blue oval round red letters
            if (abs(neAt.x) < 0.5 && abs(neAt.y) < 0.35) {
              float neRound = length(neAt / vec2(0.34, 0.19)), neSoft = nePx.x / 0.2;
              giNeon = smoothstep(0.02, 0.05, vGiGlow.g) * (vec3(0.12, 0.35, 1.6) * giBar(0.09 - abs(neRound - 1.0), neSoft) + vec3(1.9, 0.12, 0.07) * giBar(0.2 - abs(neAt.x), nePx.x) * giBar(0.065 - abs(neAt.y), nePx.y) * mix(step(abs(fract(neAt.x / 0.1) - 0.5), 0.36), 0.72, clamp(nePx.x / 0.04 - 0.3, 0.0, 1.0)));
            }`;
  // A glass wall, a hall or a stair of the campus: the eye's way goes on to the back wall, the floor or the ceiling as in a shop, and past desks and seats in between. Lamps in rows along the whole wall, so panes beside
  // each other look into one space. One window by itself, and all glass of a residence hall, may be a student's room: no room is drawn there (the repository has no interiors of housing), only light that is strongest near a lamp. UNVERIFIED, by eye.
  const PANE_HALL = `
          if (vGiGlow.a > 0.5) {
            vec3 haE = normalize(-vViewPosition), haIn = -normalize(vNormal) * faceDirection, haSide = normalize(cross(vNormal, giUpward));
            vec2 haWay = vec2(dot(haE, haSide), dot(haE, giUpward)) / max(dot(haE, haIn), 0.06);
            float haHigh = clamp(length(giRise) / max(length(vec2(dFdx(vGi.y), dFdy(vGi.y))), 1e-6), 2.4, 9.0), haDeep = mix(6.0, 9.0, smoothstep(4.0, 7.0, haHigh)), haEnd = (haWay.y > 0.0 ? 1.0 - vGi.y : vGi.y) * haHigh / max(abs(haWay.y), 1e-4);
            // the side walls stand half a metre past the ends of the glass wall
            vec2 haAlong = vec2(dFdx(vGi.x), dFdy(vGi.x)), haShare = vec2(dFdx(vGiTone.r), dFdy(vGiTone.r)); float haWide = min(length(haAlong) / max(length(haShare), 1e-6), 200.0), haTurn = dot(haAlong, haShare) < 0.0 ? 1.0 - vGiTone.r : vGiTone.r;
            float haSideEnd = ((haWay.x > 0.0 ? 1.0 - haTurn : haTurn) * haWide + 0.5) / max(abs(haWay.x), 1e-4); bool haSideWall = haSideEnd < min(haDeep, haEnd); haEnd = min(haEnd, haSideEnd);
            float haAt = 0.4 * haDeep, haSeat = floor((vGi.x + haWay.x * haAt) / 1.7), haDesk = step(1.2, vGiGlow.a) * step(haAt, haEnd) * step(0.45, fract(haSeat * 0.618)) * giBar(0.72 + 0.35 * fract(haSeat * 0.755) - vGi.y * haHigh - haWay.y * haAt, giW.x * (1.0 + haAt / max(length(vViewPosition), 0.5))), haGo = mix(min(haDeep, haEnd), haAt, haDesk);
            vec3 haP = vec3(vGi.x + haWay.x * haGo, vGi.y * haHigh + haWay.y * haGo, haGo); float haPx = giW.x * (1.0 + haGo / max(length(vViewPosition), 0.5)), haOver = haHigh - haP.y, haDoor = haP.x / 4.6;
            bool haBack = haEnd >= haDeep || haDesk > 0.5; vec2 haLamp = (fract(vec2(haP.x / 2.4, (haP.z - 0.3) / 3.0)) - 0.5) * vec2(2.4, 3.0);
            vec3 haPaint = vGiGlow.a < 0.9 ? vec3(haBack ? 0.55 : 0.45) : haDesk > 0.5 ? vec3(0.2, 0.15, 0.11) : haSideWall ? vec3(0.42, 0.39, 0.33) : !haBack ? (haWay.y > 0.0 ? vec3(0.4, 0.39, 0.36) : vec3(0.2, 0.17, 0.14)) : mix(vec3(0.5, 0.46, 0.39), vec3(0.17, 0.11, 0.08), step(0.7, fract(floor(haDoor) * 0.618)) * giBar(0.5 - abs(fract(haDoor) - 0.5) * 4.6, haPx) * giBar(2.1 - haP.y, haPx));
            float haNear = 0.3 + 1.2 / (1.0 + (haBack || haSideWall ? haLamp.x * haLamp.x : dot(haLamp, haLamp)) + 0.45 * haOver * haOver);
            giLamps = !haBack && !haSideWall && haWay.y > 0.0 ? giBar(0.3 - abs(haLamp.x), haPx) * giBar(0.6 - abs(haLamp.y), 2.0 * haPx) * min(1.0, 0.6 / haPx) * smoothstep(0.06, 0.15, vGiGlow.g) * (1.0 - giCover) : 0.0;
            giRoom = mix(haPaint * 1.9 * haNear * exp(-0.04 * haP.z), vec3(0.6), giCover);
          } else { vec2 giOff = vec2(vGi.x - 1.4 * fract(vGiTone.r * 37.0) + 0.7, 1.1 - vGi.y); giRoom = vec3(mix(0.4 + 1.1 / (1.0 + 3.0 * dot(giOff, giOff)), 0.8, 0.6 * giCover)); }`;
  const PANE_LOOK = town => `
          vec2 giW = fwidth(vGi.xy) + 1e-4, giEdge = clamp((vec2(vGi.y, abs(vGi.x)) - vGi.zw) / giW.yx + 0.5, 0.0, 1.0);
          float giCover = max(giEdge.x, giEdge.y);
          vec3 giDx = dFdx(vViewPosition), giDy = dFdy(vViewPosition), giUpward = viewMatrix[1].xyz;
          vec2 giRise = vec2(dot(giDx, giUpward), dot(giDy, giUpward)), giAlong = vec2(length(giDx - giRise.x * giUpward), length(giDy - giRise.y * giUpward));
          float giLamps = 0.0; vec3 giBlind = vGiTone.rgb, giNeon = vec3(0.0), giRoom = vec3(1.0);${town ? `
          vec2 giMetres = vec2(length(giAlong) / max(length(vec2(dFdx(vGi.x), dFdy(vGi.x))), 1e-6), length(giRise) / max(length(vec2(dFdx(vGi.y), dFdy(vGi.y))), 1e-6));
          if (vGiGlow.a > 0.5) {
${PANE_SHOP}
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
      if (vol) Object.assign(sh.uniforms, giUniforms); if (town) { if (!shops.giShops.value) makeShops(); Object.assign(sh.uniforms, shops); }
      sh.uniforms.giCity = CITY; sh.uniforms.giLit = LIT; sh.uniforms.giDull = DULL;
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', `#include <common>\n${vol ? 'varying vec3 vGiPos; varying vec3 vGiNrm;' : ''} ${town ? `uniform highp sampler2D giShops; ${VARY}` : ''} attribute vec4 room; varying vec4 vGi; varying vec4 vGiTone; varying vec4 vGiGlow; uniform float giCity; uniform float giLit; uniform float giDull;\nconst float PALE = 0.34; // the share of homes with something pale behind the glass by day`)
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
          ${vol ? 'varying vec3 vGiPos; varying vec3 vGiNrm;' : ''} varying vec4 vGi; varying vec4 vGiTone; varying vec4 vGiGlow; ${town ? VARY + SHOP_PICTURE : ''}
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
              diffuseColor.rgb = mix(vec3(0.024, 0.027, 0.031), giBlind, giCover);
              totalEmissiveRadiance += vGiGlow.rgb * giRoom * mix(1.0, 1.25, giCover) + vec3(1.5, 1.35, 1.1) * giLamps + giNeon;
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
