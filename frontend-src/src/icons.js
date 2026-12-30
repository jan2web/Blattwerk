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
  book: 'M12 6c-2-1.500-5-2-8-2v14c3 0 6 .5 8 2 2-1.500 5-2 8-2V4c-3 0-6 .5-8 2zM12 6v14',
  warmth: 'M14 14V5a2 2 0 0 0-4 0v9a4 4 0 1 0 4 0zM12 10v7',
  sun: 'M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM12 3v2M12 19v2M3 12h2M19 12h2M5.600 5.600l1.400 1.400M17 17l1.400 1.400M18.400 5.600L17 7M7 17l-1.400 1.400',
  heating: 'M6 6v12M10 6v12M14 6v12M18 6v12M4 8h16M4 16h16',
  spot: 'M12 21s6-6 6-11a6 6 0 0 0-12 0c0 5 6 11 6 11zM12 8a2 2 0 1 0 0 4 2 2 0 0 0 0-4z',
  air: 'M3 9h11a2.500 2.500 0 1 0-2.500-2.500M3 13h15a2.500 2.500 0 1 1-2.500 2.500M3 17h7',
};

export const icon = (name, size = 24, width = 1.8) =>
  html`<svg class="icon" aria-hidden="true" width=${size} height=${size} viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width=${width} stroke-linecap="round" stroke-linejoin="round"><path d=${paths[name]} /></svg>`;
