import { html, nothing, svg } from 'lit';
import { SIDES, moveCell } from './model.js';

const FIELD = 36;
const X = 52;
const Y = 24;
const LEAF = 'M5 19c0-8 5-13 14-14 0 9-4 14-11 14zM5 19c2-4 5-7 9-9';
const COLORS = { perfect: ['#a8d8bd', 0.62], good: ['#a8d8bd', 0.34], much_sun: ['#f3b98a', 0.42], burning: ['#f2948f', 0.5], dark: ['#ffffff', 0.06], too_dark: ['#ffffff', 0.02] };
const WALLS = { n: [X + 96, Y - 4, 96, 8], s: [X + 96, Y + 284, 96, 8], e: [X + 284, Y + 96, 8, 96], w: [X - 4, Y + 96, 8, 96] };

/** The room from above. With `pick` the plant can be moved by tapping or with the arrow keys. */
export function plan({ t, windows, cells, cell = null, label, pick }) {
  const tap = (event) => {
    const box = event.currentTarget.getBoundingClientRect();
    const at = (value) => Math.max(0, Math.min(7, Math.floor(value / FIELD)));
    pick(at(((event.clientY - box.top) / box.height) * 336 - Y) * 8 + at(((event.clientX - box.left) / box.width) * 392 - X));
  };
  const press = (event) => {
    const next = moveCell(cell, event.key);
    if (!event.key.startsWith('Arrow')) return;
    event.preventDefault();
    if (next !== cell) pick(next);
  };
  return html`<svg class="plan ${pick ? 'live' : ''}" viewBox="0 0 392 336" role=${pick ? 'application' : 'img'} tabindex=${pick ? 0 : nothing} aria-label="${t.planLabel} ${label}" @click=${pick ? tap : nothing} @keydown=${pick ? press : nothing}>
    <rect x=${X} y=${Y} width="288" height="288" rx="20" fill="#ffffff08" stroke="#ffffff3d" stroke-width="2.5"></rect>
    ${windows.length ? cells?.map(({ kind }, n) => svg`<rect x=${X + (n % 8) * FIELD + 1.5} y=${Y + Math.floor(n / 8) * FIELD + 1.5} width="33" height="33" rx="9" fill=${COLORS[kind][0]} opacity=${COLORS[kind][1]}></rect>`) : nothing}
    ${SIDES.map((side) => svg`<rect x=${WALLS[side][0]} y=${WALLS[side][1]} width=${WALLS[side][2]} height=${WALLS[side][3]} rx="4" fill=${windows.includes(side) ? '#f0cf8a' : '#ffffff24'}></rect>`)}
    <g text-anchor="middle"><text x="196" y="13">${t.sides.n}</text><text x="196" y="332">${t.sides.s}</text><text transform="translate(362 168) rotate(90)">${t.sides.e}</text><text transform="translate(34 168) rotate(-90)">${t.sides.w}</text></g>
    ${cell === null ? nothing : svg`<g class="pin" style="transform:translate(${X + (cell % 8) * FIELD + 18}px,${Y + Math.floor(cell / 8) * FIELD + 18}px)"><circle r="19" fill="#f3f2ef"></circle><path transform="translate(-11 -11) scale(.92)" d=${LEAF} fill="none" stroke="#181b22" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"></path></g>`}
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
