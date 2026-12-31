import { css } from 'lit';

/** The look without a Nordlicht dashboard. */
export const USUAL = 'calm';

const CARD = 'custom:raum-dashboard-card';
// How the card of Nordlicht calls its styles. Older versions have only the first one and no field for it.
const NAMES = { alt: 'classic', ruhig: 'calm', bunt: 'pop' };

/** The look of the first Nordlicht card anywhere in a dashboard, or null. */
export function lookOf(config) {
  if (!config || typeof config !== 'object') return null;
  if (config.type === CARD) return NAMES[config.style ?? 'alt'] ?? USUAL;
  for (const value of Object.values(config)) {
    const look = lookOf(value);
    if (look) return look;
  }
  return null;
}

/** The dashboards of a home, the one that opens at the start first. */
export function dashboards(hass, stored) {
  const start = hass.userData?.default_panel || hass.systemData?.default_panel || stored || 'lovelace';
  return Object.values(hass.panels ?? {}).filter((panel) => panel.component_name === 'lovelace').map((panel) => panel.url_path).sort((a, b) => (b === start) - (a === start) || (b === 'lovelace') - (a === 'lovelace'));
}

/** The look of the Nordlicht dashboard of this person, or null. */
export async function findLook(hass) {
  let stored = null;
  try {
    stored = JSON.parse(localStorage.getItem('defaultPanel'));
  } catch {
    // Then the order of Home Assistant counts.
  }
  const looks = await Promise.all(dashboards(hass, stored).map((path) =>
    // A dashboard without a config of its own answers with an error.
    hass.connection.sendMessagePromise({ type: 'lovelace/config', url_path: path === 'lovelace' ? null : path, force: false }).then(lookOf, () => null)));
  return looks.find(Boolean) ?? null;
}

// What the other two looks change. "calm" is the page as it is in styles.js.
export const looks = css`
  :host([look='classic']) {
    --card: rgba(255, 255, 255, 0.045);
    --dent: rgba(255, 255, 255, 0.13);
    --line: rgba(255, 255, 255, 0.16);
    --text: #f6f6f8;
    --quiet: #d3d4d9;
    --sheet: #1d1e22;
    --ink: #141417;
    --light: #f5c04e;
    --blue: #6cb2f7;
    --good: #6fdc8f;
    --red: #ff7f76;
    --warn: #ffa148;
    --display: 'Segoe UI', Roboto, system-ui, -apple-system, sans-serif;
    background: #101012;
  }
  :host([look='classic']) .sky > div { background: radial-gradient(circle at 18% 8%, #2c2d32, transparent 42%), radial-gradient(circle at 85% 75%, #25272b, transparent 45%); }
  :host([look='classic']) :is(h1, h2) { font-weight: 700; }
  :host([look='classic']) .card { border-radius: 28px; }
  :host([look='classic']) .icon { stroke-width: 1.8; }
  :host([look='classic']) .disc { background: none; color: var(--text); width: 28px; height: 28px; }
  :host([look='classic']) .disc .icon { width: 24px; height: 24px; }
  :host([look='classic']) .disc.good { color: var(--good); }
  :host([look='classic']) .disc.warn { color: var(--warn); }
  :host([look='classic']) .disc.red { color: var(--red); }
  :host([look='classic']) .disc.blue { color: var(--blue); }
  :host([look='classic']) .disc.light { color: var(--light); }
  :host([look='classic']) .pick button { padding-inline-start: 18px; }
  :host([look='classic']) .pick [aria-pressed='true'] .disc { background: none; color: var(--ink); }
  :host([look='classic']) .note { padding-inline-start: 20px; }
  :host([look='classic']) .part { grid-template-columns: 28px minmax(0, 1fr); }
  :host([look='classic']) .todo { background: none; border: 0; border-radius: 0; display: grid; gap: 12px; overflow: visible; }
  :host([look='classic']) .todo > * { border: 1px solid var(--line); border-radius: 33px; padding: 8px 9px 8px 18px; }
  :host([look='classic']) .todo > :has(.disc.blue) { background: #184b80; }
  :host([look='classic']) .todo > :has(.disc.warn) { background: #9e4616dc; }
  :host([look='classic']) .todo > :has(.disc.good) { background: #0f5c43; }
  :host([look='classic']) .todo > :has(.disc.red) { background: #8c2f2b; }
  :host([look='classic']) .todo > :has(.disc.light) { background: #6f5312; }
  :host([look='classic']) .todo > * .disc { color: var(--text); }
  :host([look='classic']) .todo small { color: #eceded; }
  :host([look='classic']) .todo :is(.pill, .round):not(.ok) { background: #0000004d; color: var(--text); }

  :host([look='pop']) {
    --card: #1f1f1f;
    --dent: #2e2e2e;
    --line: #0c0c0c;
    --text: #fff;
    --quiet: #d2d2d2;
    --sheet: #161616;
    --ink: #0c0c0c;
    --light: #ffd900;
    --blue: #54c4ff;
    --good: #1fc46b;
    --red: #ff5b4a;
    --warn: #ff8a3d;
    background: #0c0c0c;
  }
  :host([look='pop']) .sky { display: none; }
  :host([look='pop']) :is(h1, h2) { font-weight: 900; letter-spacing: -0.035em; }
  :host([look='pop']) b { font-weight: 700; }
  :host([look='pop']) .icon { stroke-width: 2.3; }
  :host([look='pop']) .number { font-weight: 900; letter-spacing: -0.04em; }
  :host([look='pop']) :is(.round, .pill, .disc, .note, .seg, .rose button, .days button, .pick button, .pictures button, .switch, .once, input, select) { border-radius: 12px; }
  :host([look='pop']) :is(.seg button, .switch) { border-radius: 9px; }
  :host([look='pop']) .seg::before { border-radius: 9px; }
  :host([look='pop']) :is(.take, .shot, .mine) { border-radius: 16px; }
  :host([look='pop']) .take { background: var(--light); }
  :host([look='pop']) .switch::after { border-radius: 6px; }
  :host([look='pop']) .card { border-radius: 16px; border: 0; }
  :host([look='pop']) dialog { border-radius: 20px 20px 0 0; border: 0; }
  :host([look='pop']) :is(.pill.main, .pill[aria-pressed='true'], .pick [aria-pressed='true'], .rose [aria-pressed='true'], .days [aria-pressed='true']) { background: var(--light); color: var(--ink); }
  :host([look='pop']) .seg::before { background: var(--light); }
  :host([look='pop']) .pick [aria-pressed='true'] :is(small, em) { color: var(--ink); }
  :host([look='pop']) .list { background: #262626; }
  :host([look='pop']) .list > * + * { border-top-width: 4px; }
  :host([look='pop']) .plan { border-radius: 0; }
  :host([look='pop']) .todo { background: none; border-radius: 0; display: grid; gap: 4px; }
  :host([look='pop']) .todo > * { background: #2e2e2e; border: 0; border-radius: 12px; padding: 0; min-height: 76px; align-items: stretch; overflow: hidden; }
  :host([look='pop']) .todo .x { align-self: center; padding: 10px 0; }
  :host([look='pop']) .todo .disc { width: 70px; height: auto; border-radius: 0; }
  :host([look='pop']) .todo .disc .icon { width: 30px; height: 30px; }
  :host([look='pop']) .todo > * > .icon { align-self: center; margin-inline-end: 14px; }
  :host([look='pop']) .todo .pill { border-radius: 0; height: auto; font-weight: 800; padding: 0 16px; }
  :host([look='pop']) .todo .round { border-radius: 0; width: 64px; height: auto; }
  :host([look='pop']) .todo .round:not(.ok) { background: #3a3a3a; }
  :host([look='pop']) .todo > :has(.disc.blue) .pill.main { background: var(--blue); }
  :host([look='pop']) .plant { padding: 4px 18px 4px 4px; }
  :host([look='pop']) .plant .pot { width: 84px; height: 84px; padding: 9px; border-radius: 12px; background: var(--tile); }
  :host([look='pop']) .plant + .plant { margin-top: 8px; }
  :host([look='pop']) :is(.level, .level i) { border-radius: 4px; }
  :host([look='pop']) .level { height: 10px; }
  :host([look='pop']) .hero { background: var(--card); border-radius: 16px; margin: 0 0 16px; padding: 4px; }
  :host([look='pop']) .hero .pot { width: 138px; height: 150px; padding: 12px; border-radius: 12px; background: var(--tile); }
`;
