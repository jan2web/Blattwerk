import { html, nothing, svg } from 'lit';
import { joined, layoutOf, moveCell, moveDoor, nearestSpot, spotAt } from './model.js';
import { calm } from './motion.js';

const FIELD = 36;
const X = 52;
const Y = 34;
const SIZE = 288;
const LEAF = 'M5 19c0-8 5-13 14-14 0 9-4 14-11 14zM5 19c2-4 5-7 9-9';
const COLORS = { perfect: ['var(--good)', 0.62], good: ['var(--good)', 0.34], much_sun: ['var(--warn)', 0.42], burning: ['var(--red)', 0.5], dark: ['#ffffff', 0.06], too_dark: ['#ffffff', 0.02] };

// The box of windows side by side on their wall: [x, y, width, height].
function box(spots, thick) {
  const wall = Math.floor(spots[0] / 3);
  const from = 10 + (spots[0] % 3) * 92;
  const long = 84 + (spots.length - 1) * 92;
  const back = SIZE - from - long;
  return [
    [X + from, Y - thick / 2, long, thick],
    [X + SIZE - thick / 2, Y + from, thick, long],
    [X + back, Y + SIZE - thick / 2, long, thick],
    [X - thick / 2, Y + back, thick, long],
  ][wall];
}

// The middle of a window, moved out of the room or into it.
function beside(spots, out) {
  const [x, y, width, height] = box(spots, 0);
  const [right, down] = [[0, -1], [1, 0], [0, 1], [-1, 0]][Math.floor(spots[0] / 3)];
  return [x + width / 2 + right * out, y + height / 2 + down * out];
}

const rect = ([x, y, width, height], fill, className = nothing) => svg`<rect class=${className} x=${x} y=${y} width=${width} height=${height} rx="5" style="fill:${fill}"></rect>`;
const button = (spots, thick, label, action, role = 'button', checked = nothing) => {
  const [x, y, width, height] = box(spots, thick);
  const press = (event) => {
    if (event.key !== 'Enter' && event.key !== ' ') return;
    event.preventDefault();
    action();
  };
  return svg`<rect class="spot" x=${x} y=${y} width=${width} height=${height} rx="14" fill="transparent" tabindex="0" role=${role} aria-checked=${checked} aria-label=${label} @click=${action} @keydown=${press}></rect>`;
};
const wall = (spot) => {
  const [x, y, width, height] = box([spot], 8);
  return svg`<rect class="wall" data-wall=${spot} x=${x} y=${y} width=${width} height=${height} rx="4"></rect>`;
};
const walls = () => svg`<rect x=${X} y=${Y} width=${SIZE} height=${SIZE} rx="20" fill="#ffffff08" stroke="#ffffff3d" stroke-width="2.5"></rect>`;

// --- The door: a leaf and the way it swings into the room. Drawn for the upper wall and then turned.

const HALF = 30;
const SETTLE = 220;
// So near to its spot, in parts of the room, the door jumps into the wall.
const CATCH = 0.2;
// In the middle of the room, before anybody has put it into a wall.
const LOOSE = [X + SIZE / 2, Y + SIZE * 0.62, 180];
const pose = ([x, y, turn]) => `transform:translate(${x}px,${y}px) rotate(${turn}deg)`;
const upright = ([, , turn]) => `transform:translate(-8px,24px) rotate(${-turn}deg)`;
const doorAt = (spot) => {
  if (spot === null) return LOOSE;
  const [x, y, turn] = spotAt(spot, SIZE);
  return [X + x, Y + y, turn];
};

// Follows the finger. Near a wall it turns into the nearest free spot, and there it stays when it is let go.
function drag(event, spot, windows, place) {
  const door = event.currentTarget;
  if (event.button || door.dataset.busy) return;
  event.preventDefault();
  const frame = door.ownerSVGElement;
  const at = ({ clientX, clientY }) => new DOMPoint(clientX, clientY).matrixTransform(frame.getScreenCTM().inverse());
  const start = at(event);
  let now = doorAt(spot);
  let aim = null;
  let held = false;
  const put = ([x, y, turn]) => {
    // The short way round.
    now = [x, y, now[2] + ((((turn - now[2]) % 360) + 540) % 360) - 180];
    door.style.cssText = pose(now);
    door.querySelector('text').style.cssText = upright(now);
  };
  const mark = (next) => frame.querySelectorAll('[data-wall]').forEach((wall) => wall.classList.toggle('aim', wall.dataset.wall === String(next)));
  const move = (next) => {
    if (next.pointerId !== event.pointerId) return;
    const { x, y } = at(next);
    if (aim === null && Math.hypot(x - start.x, y - start.y) < 6) return;
    const [far, nearest] = nearestSpot((x - X) / SIZE, (y - Y) / SIZE, windows);
    aim = nearest;
    const caught = far < CATCH;
    door.classList.toggle('glide', caught || held);
    held = caught;
    const within = (value, from) => Math.max(from, Math.min(from + SIZE, value));
    put(caught ? doorAt(aim) : [within(x, X), within(y, Y), doorAt(aim)[2]]);
    mark(aim);
  };
  const end = (last) => {
    if (last.pointerId !== event.pointerId) return;
    for (const [name, listen] of listeners) door.removeEventListener(name, listen);
    if (aim === null) return;
    const next = last.type === 'pointerup' ? aim : spot;
    door.dataset.busy = 'yes';
    door.classList.add('glide');
    put(doorAt(next));
    mark(null);
    setTimeout(() => {
      delete door.dataset.busy;
      door.classList.remove('glide');
      door.style.cssText = pose(doorAt(next));
      door.querySelector('text').style.cssText = upright(doorAt(next));
      if (next !== spot) place(next);
    }, calm() ? 0 : SETTLE);
  };
  const listeners = [['pointermove', move], ['pointerup', end], ['pointercancel', end]];
  for (const [name, listen] of listeners) door.addEventListener(name, listen);
  door.setPointerCapture(event.pointerId);
}

// A finger on the door must not scroll the sheet.
const still = { handleEvent: (event) => event.preventDefault(), passive: false };

function doorway({ t, spot, windows = [], place, named = true }) {
  const where = doorAt(spot);
  const press = (event) => {
    if (!event.key.startsWith('Arrow')) return;
    event.preventDefault();
    const next = moveDoor(spot, event.key, windows);
    if (next !== spot) place(next);
  };
  const inside = svg`<g class=${spot === null ? 'loose' : ''}>
    <rect class="grip" x="-42" y="-14" width="84" height="84" rx="14" fill="transparent"></rect>
    ${spot === null ? nothing : svg`<rect class="gap" x=${-HALF} y="-4" width=${2 * HALF} height="8"></rect>`}
    <path class="swing" d="M${-HALF} 0V${2 * HALF}A${2 * HALF} ${2 * HALF} 0 0 0 ${HALF} 0Z"></path><path class="leaf" d="M${-HALF} 1V${2 * HALF - 2}"></path>
    ${named ? svg`<text text-anchor="middle" dominant-baseline="central" style=${upright(where)}>${t.door}</text>` : nothing}</g>`;
  return place
    ? svg`<g class="door" style=${pose(where)} tabindex="0" role="button" aria-label=${t.doorLabel(spot === null ? null : t.spotNames[spot])} @pointerdown=${(event) => drag(event, spot, windows, place)} @touchstart=${still} @keydown=${press}>${inside}</g>`
    : svg`<g class="door" style=${pose(where)} pointer-events="none">${inside}</g>`;
}

/** The room from above. With `pick` the plant can be moved by tapping or with the arrow keys. */
export function plan({ t, windows, door = null, cells, cell = null, label, pick }) {
  const tap = (event) => {
    const frame = event.currentTarget.getBoundingClientRect();
    const at = (value) => Math.max(0, Math.min(7, Math.floor(value / FIELD)));
    pick(at(((event.clientY - frame.top) / frame.height) * 356 - Y) * 8 + at(((event.clientX - frame.left) / frame.width) * 392 - X));
  };
  const press = (event) => {
    const next = moveCell(cell, event.key);
    if (!event.key.startsWith('Arrow')) return;
    event.preventDefault();
    if (next !== cell) pick(next);
  };
  const groups = joined(windows);
  // Walls without a window get their letter only if the room is not slanted.
  const { top, own } = layoutOf(windows);
  const bare = top === null || Object.keys(own).length ? [] : [0, 1, 2, 3].filter((wall) => !windows.some(([spot]) => Math.floor(spot / 3) === wall)).map((wall) => ({ spots: [wall * 3 + 1], faces: (top + wall * 90) % 360 }));
  return html`<svg class="plan ${pick ? 'live' : ''}" viewBox="0 0 392 356" role=${pick ? 'application' : 'img'} tabindex=${pick ? 0 : nothing} aria-label="${t.planLabel} ${label}" @click=${pick ? tap : nothing} @keydown=${pick ? press : nothing}>
    ${walls()}
    ${windows.length ? cells?.map(({ kind }, n) => svg`<rect x=${X + (n % 8) * FIELD + 1.5} y=${Y + Math.floor(n / 8) * FIELD + 1.5} width="33" height="33" rx="9" style="fill:${COLORS[kind][0]}" opacity=${COLORS[kind][1]}></rect>`) : nothing}
    ${groups.map(({ spots }) => rect(box(spots, 11), 'var(--light)'))}
    ${door === null ? nothing : doorway({ t, spot: door })}
    <g text-anchor="middle">${[...groups, ...bare].map(({ spots, faces }) => { const [x, y] = beside(spots, 22); return svg`<text x=${x} y=${y + 5}>${t.short[faces / 45]}</text>`; })}</g>
    ${cell === null ? nothing : svg`<g class="pin" style="transform:translate(${X + (cell % 8) * FIELD + 18}px,${Y + Math.floor(cell / 8) * FIELD + 18}px)"><circle r="19" style="fill:var(--text)"></circle><path transform="translate(-11 -11) scale(.92)" d=${LEAF} fill="none" style="stroke:var(--ink)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"></path></g>`}
  </svg>`;
}

/**
 * An empty room in which one taps where the windows are. The door is dragged into its wall; with `loose`
 * it lies in the middle until then. Without `toggle` a tap on a wall puts the door there.
 */
export function drawing({ t, windows, door = null, loose = false, toggle, place }) {
  const chosen = windows.map(([spot]) => spot);
  return html`<svg class="plan" viewBox="0 0 392 356" role="group" aria-label=${t.planLabel}>
    ${walls()}
    ${t.spotNames.map((_, spot) => (chosen.includes(spot) || spot === door ? nothing : wall(spot)))}
    ${joined(windows).map(({ spots }) => rect(box(spots, 11), 'var(--light)', 'window'))}
    ${t.spotNames.map((name, spot) => {
      if (spot === door) return nothing;
      if (toggle) return button([spot], 54, name, () => toggle(spot), 'checkbox', String(chosen.includes(spot)));
      return chosen.includes(spot) ? nothing : button([spot], 54, t.doorHere(name), () => place(spot));
    })}
    ${!toggle || chosen.length || (loose && door === null) ? nothing : svg`<text x="196" y="184" text-anchor="middle" pointer-events="none">${t.drawHere}</text>`}
    ${door === null && !loose ? nothing : doorway({ t, spot: door, windows, place })}
  </svg>`;
}

/** The room with the one window that is meant in red. With `choose` another one can be taken. */
export function pointing({ t, windows, open = [], door = null, spot, choose }) {
  const groups = joined(windows);
  return html`<svg class="plan small" viewBox="14 -4 364 364" role=${choose ? 'group' : 'img'} aria-label="${t.planLabel} ${t.spotNames[spot]}">
    ${walls()}
    ${groups.map(({ spots }) => (spots.includes(spot) ? rect(box(spots, 18), 'var(--red)') : rect(box(spots, 11), '#ffffff59')))}
    ${door === null ? nothing : doorway({ t, spot: door, named: false })}
    <g text-anchor="middle">${groups.map(({ spots, faces }) => { if (faces === null) return nothing; const [x, y] = beside(spots, -34); return svg`<text class=${spots.includes(spot) ? 'here' : ''} x=${x} y=${y + 10}>${t.short[faces / 45]}${open.includes(spots[0]) ? '?' : ''}</text>`; })}</g>
    ${choose ? groups.filter(({ spots }) => !spots.includes(spot)).map(({ spots }) => button(spots, 96, t.takeWindow(t.spotNames[spots[0]]), () => choose(spots[0]))) : nothing}
  </svg>`;
}

/** Twelve bars of light and a dashed line for what the plant needs. */
export function year({ t, lang, months, need }) {
  const top = Math.max(need * 1.6, Math.min(need * 3.2, Math.max(...months)));
  const name = (month, format) => new Date(2027, month, 1).toLocaleDateString(lang, { month: format });
  const label = months.map((lux, month) => `${name(month, 'long')} ${Math.round((lux / need) * 100)} %`).join(', ');
  return html`<div class="year" role="img" aria-label=${t.yearLabel(label)}>${months.map((lux) => html`<i class=${lux < need ? 'low' : ''} style="height:${Math.min(100, (lux / top) * 100)}%"></i>`)}<u style="bottom:${(need / top) * 100}%"></u></div>
    <div class="months" aria-hidden="true">${months.map((_, month) => html`<small>${name(month, 'narrow')}</small>`)}</div>
    <small>${t.yearHelp}</small>`;
}
