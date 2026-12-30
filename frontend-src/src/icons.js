import { html } from 'lit';

const paths = {
  leaf: 'M5 20c0-9 5-15 15-16 0 10-5 15-12 14M5 20c2-5 5-8 9-10',
  drop: 'M12 3s6 6.500 6 11a6 6 0 0 1-12 0c0-4.500 6-11 6-11z',
  calendar: 'M5 6h14v14H5zM5 10h14M9 3v4M15 3v4',
  sensor: 'M7 7h10v10H7zM10 3v4M14 3v4M10 17v4M14 17v4M3 10h4M3 14h4M17 10h4M17 14h4',
  alert: 'M12 4l9 16H3zM12 10v4M12 17v.01',
  room: 'M4 11l8-7 8 7v9H4zM10 20v-6h4v6',
  limit: 'M4 7h9M17 7h3M4 17h3M11 17h9M15 4.500v5M9 14.500v5',
  pen: 'M5 19l1-4L16 5l3 3L9 18z',
  redo: 'M19 12a7 7 0 1 1-2-5M19 4v4h-4',
  bin: 'M5 7h14M10 7V4h4v3M7 7l1 13h8l1-13',
  menu: 'M4 7h16M4 12h16M4 17h16',
  close: 'M6 6l12 12M18 6L6 18',
  back: 'M14 6l-6 6 6 6',
  plus: 'M12 5v14M5 12h14',
  minus: 'M5 12h14',
  check: 'M5 13l4 4L19 7',
};

export const icon = (name, size = 24, width = 1.8) =>
  html`<svg class="icon" aria-hidden="true" width=${size} height=${size} viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width=${width} stroke-linecap="round" stroke-linejoin="round"><path d=${paths[name]} /></svg>`;
