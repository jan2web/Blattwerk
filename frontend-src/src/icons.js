import { html } from 'lit';
import { unsafeSVG } from 'lit/directives/unsafe-svg.js';

const paths = {
  minus: '<path d="M6 12h12"/>',
  info: '<circle cx="12" cy="12" r="8.500"/><path d="M12 11v5M12 8v.1"/>',
  leaf: '<path d="M5 19c0-8 5-13 14-14 0 9-4 14-11 14zM5 19c2-4 5-7 9-9"/>',
  drop: '<path d="M12 4c3.500 4.500 5.500 7 5.500 10a5.500 5.500 0 0 1-11 0c0-3 2-5.500 5.500-10z"/>',
  plus: '<path d="M12 6v12M6 12h12"/>',
  close: '<path d="M7 7l10 10M17 7 7 17"/>',
  back: '<path d="m15 5-7 7 7 7"/>',
  go: '<path d="m9 5 7 7-7 7"/>',
  check: '<path d="m5 13 4 4L19 7"/>',
  warmth: '<path d="M10 13.500V5a2 2 0 0 1 4 0v8.500a4 4 0 1 1-4 0z"/>',
  air: '<path d="M4 9c2-2 4 2 6 0s4 2 6 0 3 0 4 0M4 15c2-2 4 2 6 0s4 2 6 0 3 0 4 0"/>',
  cold: '<path d="M12 3v18M4.200 7.500l15.600 9M19.800 7.500l-15.600 9"/>',
  feed: '<path d="M9 3h6v4l2 3v9a2 2 0 0 1-2 2H9a2 2 0 0 1-2-2v-9l2-3zM10 15h4M12 13v4"/>',
  cut: '<circle cx="6.500" cy="17.500" r="2.500"/><circle cx="17.500" cy="17.500" r="2.500"/><path d="M8 15.500 16 4M16 15.500 8 4"/>',
  pot: '<path d="M5 9h14M6.500 9 8 20h8l1.500-11M12 9V4M12 6c1-2 2.500-2.500 4-2.500"/>',
  wipe: '<path d="M5 6h14v10c-2 2-4-1-7 1s-5 0-7 1z"/>',
  window: '<rect x="5" y="3" width="14" height="18" rx="1.500"/><path d="M12 3v18M5 12h14"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.600 5.600 7 7M17 17l1.400 1.400M18.400 5.600 17 7M7 17l-1.400 1.400"/>',
  sunrise: '<path d="M4 18h16M7 18a5 5 0 0 1 10 0M12 11V5M9.500 7.500 12 5l2.500 2.500"/>',
  sunset: '<path d="M4 18h16M7 18a5 5 0 0 1 10 0M12 5v6M9.500 8.500 12 11l2.500-2.500"/>',
  cloud: '<path d="M7 18a4 4 0 0 1 0-8 5 5 0 0 1 9.500-1A4.500 4.500 0 0 1 17 18z"/>',
  none: '<path d="M5 4h14v16H5zM5 4l14 16"/>',
  heating: '<path d="M6 6v12M10 6v12M14 6v12M18 6v12M4 8h16M4 16h16"/>',
  floor: '<path d="M4 20h16M7 16c-1.500-2 1.500-3 0-5.500M12 16c-1.500-2 1.500-3 0-5.500M17 16c-1.500-2 1.500-3 0-5.500"/>',
  oven: '<path d="M12 4c1 4 5 5 5 10a5 5 0 0 1-10 0c0-2 1-3 2-4 0 2 1 3 2 3 1-3-1-5 1-9z"/>',
  bell: '<path d="M6 17v-6a6 6 0 0 1 12 0v6l1.500 1h-15zM10 21h4"/>',
  sensor: '<path d="M7 7h10v10H7zM10 3v4M14 3v4M10 17v4M14 17v4M3 10h4M3 14h4M17 10h4M17 14h4"/>',
  calendar: '<path d="M5 6h14v14H5zM5 10h14M9 3v4M15 3v4"/>',
  room: '<path d="m4 11 8-7 8 7v9H4zM10 20v-6h4v6"/>',
  spot: '<path d="M12 21s6-6 6-11a6 6 0 0 0-12 0c0 5 6 11 6 11z"/><circle cx="12" cy="10" r="2"/>',
  book: '<path d="M12 6c-2-1.500-5-2-8-2v14c3 0 6 .5 8 2 2-1.500 5-2 8-2V4c-3 0-6 .5-8 2zM12 6v14"/>',
  pen: '<path d="m5 19 1-4L16 5l3 3L9 18z"/>',
  bin: '<path d="M5 7h14M9 7V4h6v3M7 7l1 13h8l1-13"/>',
  eye: '<path d="M12 3v6M8 5l4 4 4-4M4 20c0-5 3-8 8-8s8 3 8 8z"/>',
  menu: '<path d="M4 7h16M4 12h16M4 17h16"/>',
  alert: '<path d="M12 4l9 16H3zM12 10v4M12 17v.01"/>',
  limit: '<path d="M4 7h9M17 7h3M4 17h3M11 17h9M15 4.500v5M9 14.500v5"/>',
  redo: '<path d="M19 12a7 7 0 1 1-2-5M19 4v4h-4"/>',
  phone: '<path d="M8 3h8a1.500 1.500 0 0 1 1.500 1.500v15A1.500 1.500 0 0 1 16 21H8a1.500 1.500 0 0 1-1.500-1.500v-15A1.500 1.500 0 0 1 8 3zM11 18h2"/>',
  rest: '<path d="M19 14.500A7.500 7.500 0 1 1 9.500 5a6 6 0 0 0 9.500 9.500z"/>',
  paw: '<path d="M12 12c-2.500 0-5 3-5 5s2 2.500 5 1.500c3 1 5 .5 5-1.500s-2.500-5-5-5zM5 10v1.500M9.500 5.500V8M14.500 5.500V8M19 10v1.500"/>',
};

export const icon = (name) => html`<svg class="icon" viewBox="0 0 24 24" aria-hidden="true">${unsafeSVG(paths[name])}</svg>`;

/** An icon on a round spot, coloured where something matters. */
export const disc = (name, color) => html`<span class="disc ${color ?? 'plain'}">${icon(name)}</span>`;
