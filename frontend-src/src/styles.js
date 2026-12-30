import { css } from 'lit';

// The look of the "Nordlicht" dashboard: always dark, glass pills on a soft glow. Colour only where something is to do.
export const styles = css`
  :host {
    --c-amber: #f5c04e;
    --c-blue: #6cb2f7;
    --c-green: #6fdc8f;
    --c-orange: #ffa148;
    --orange: #8a4a1c;
    --blue: #214c7e;
    --green: #1c5c3f;
    --red: #8c2f35;
    --bad: #ff9a92;
    --text: #f6f6f8;
    --soft: #d3d4d9;
    --tile: rgba(38, 41, 50, 0.74);
    --raised: rgba(255, 255, 255, 0.13);
    --line: rgba(255, 255, 255, 0.16);
    --sheet: #1c1c20;
    display: block;
    position: relative;
    min-height: 100%;
    background: #0a0c14;
    color: var(--text);
    color-scheme: dark;
    font-family: var(--ha-font-family-body, 'Segoe UI', system-ui, -apple-system, Roboto, sans-serif);
    font-size: 16px;
    line-height: 1.35;
    -webkit-font-smoothing: antialiased;
  }
  * { box-sizing: border-box; }
  h1, h2, h3, p { margin: 0; }
  h1 { font-size: 30px; line-height: 1.15; font-weight: 700; letter-spacing: -0.01em; overflow-wrap: anywhere; }
  h2 { font-size: 24px; line-height: 1.2; font-weight: 700; overflow-wrap: anywhere; }
  h3 { font-size: 18px; line-height: 1.3; font-weight: 700; }
  .icon { flex: none; display: block; }
  .soft { color: var(--soft); }
  .g { color: var(--c-green); }
  .b { color: var(--c-blue); }
  .o { color: var(--c-orange); }
  .a { color: var(--c-amber); }
  .error { color: var(--bad); }

  .glow { position: absolute; inset: 0; overflow: clip; pointer-events: none; }
  .glow > div { position: sticky; top: 0; height: min(100%, 100vh);
    background:
      radial-gradient(70% 34% at 92% 8%, rgba(23, 105, 95, 0.9), transparent),
      radial-gradient(75% 40% at 0% 48%, rgba(38, 63, 134, 0.85), transparent),
      radial-gradient(70% 40% at 100% 86%, rgba(68, 41, 111, 0.8), transparent); }
  .page { position: relative; max-width: 640px; margin: 0 auto; padding: 20px 14px 32px; display: flex; flex-direction: column; gap: 14px; }
  .page { min-height: calc(100vh - var(--safe-area-inset-top, 0px) - var(--safe-area-inset-bottom, 0px)); min-height: calc(100dvh - var(--safe-area-inset-top, 0px) - var(--safe-area-inset-bottom, 0px)); }
  .grow { flex: 1; display: flex; flex-direction: column; justify-content: center; align-items: center; gap: 18px; text-align: center; }
  .grow p { max-width: 40ch; font-size: 18px; color: var(--soft); }
  .badge { width: 88px; height: 88px; border-radius: 44px; border: 1px solid var(--line); background: var(--green); color: var(--c-green); display: grid; place-items: center; }
  .head { display: flex; align-items: center; gap: 12px; margin-bottom: 4px; }
  .head > div { flex: 1; min-width: 0; }

  button, input, select { font: inherit; color: inherit; }
  button { border: 0; cursor: pointer; touch-action: manipulation; -webkit-tap-highlight-color: transparent; transition: background 0.15s, transform 0.1s; }
  button:not(:disabled):active { transform: scale(0.98); }
  button:focus-visible, input:focus-visible, select:focus-visible { outline: 3px solid #9fd0ff; outline-offset: 2px; }
  button:disabled { cursor: default; }
  .round { width: 46px; height: 46px; flex: none; padding: 0; border-radius: 50%; background: var(--raised); display: grid; place-items: center; }
  .round:disabled { opacity: 0.4; }
  .act { min-height: 50px; padding: 8px 20px; border: 1px solid var(--line); border-radius: 25px; background: var(--tile); font-weight: 600; line-height: 1.25; display: flex; align-items: center; justify-content: center; gap: 10px; }
  .act:disabled { opacity: 0.55; }
  .sheet .act { background: rgba(255, 255, 255, 0.11); }
  .act.orange, .pill.orange, .state.orange { background: var(--orange); }
  .act.blue { background: var(--blue); }
  .act.green, .pill.green { background: var(--green); }
  .sheet .act.blue { background: var(--blue); }
  .sheet .act.green, .sheet .pill.green { background: var(--green); }
  .act.red, .sheet .act.red { background: var(--red); }
  .act.wide { width: 100%; }
  .plain { min-height: 46px; padding: 8px 14px; border-radius: 23px; background: transparent; font-weight: 600; color: var(--soft); }
  .plain.error { color: var(--bad); }

  .banner { min-height: 50px; padding: 8px 20px; border: 1px solid var(--line); border-radius: 25px; background: var(--tile); font-weight: 600; display: flex; align-items: center; justify-content: center; gap: 10px; }
  .banner.orange { background: var(--orange); }
  .banner.green { background: var(--green); }

  section { display: flex; flex-direction: column; gap: 10px; }
  section > h3 { margin: 8px 6px 0; }
  .pill { display: flex; align-items: center; gap: 13px; width: 100%; min-height: 64px; padding: 8px 18px; border: 1px solid var(--line); border-radius: 32px; background: var(--tile); text-align: start; }
  .sheet .pill { background: rgba(255, 255, 255, 0.08); }
  .pill:disabled { opacity: 0.5; }
  .x { flex: 1; min-width: 0; }
  .x > * { display: block; overflow-wrap: anywhere; }
  .x small { font-size: 14px; line-height: 19px; color: #e4e4e8; }
  .x b { font-size: 17px; line-height: 22px; font-weight: 600; }
  .pct { font-weight: 600; font-variant-numeric: tabular-nums; white-space: nowrap; }

  .state { border: 1px solid var(--line); border-radius: 32px; padding: 20px; display: flex; flex-direction: column; gap: 14px; background: var(--tile); }
  .sheet .state { background: rgba(255, 255, 255, 0.08); }
  .state .top { display: flex; justify-content: space-between; align-items: baseline; gap: 12px; }
  .state .top b { font-size: 22px; line-height: 1.2; }
  .state .top em { font-style: normal; font-size: 28px; font-weight: 600; font-variant-numeric: tabular-nums; white-space: nowrap; }
  .bar { position: relative; height: 10px; border-radius: 5px; background: rgba(255, 255, 255, 0.18); }
  .bar i { position: absolute; inset: 0 auto 0 0; border-radius: 5px; background: #fff; }
  .bar u { position: absolute; top: -5px; width: 3px; height: 20px; margin-inline-start: -1px; border-radius: 2px; background: var(--c-amber); }
  .card { border: 1px solid var(--line); border-radius: 32px; padding: 18px; background: rgba(15, 17, 24, 0.66); display: flex; flex-direction: column; gap: 12px; }

  .card ul { margin: 0; padding: 0; list-style: none; display: flex; flex-direction: column; gap: 14px; }
  .card li { display: flex; align-items: center; gap: 13px; }
  .now { text-align: end; white-space: nowrap; font-variant-numeric: tabular-nums; }
  .now > * { display: block; }
  .now small { font-size: 14px; line-height: 19px; color: #e4e4e8; }
  .now b { font-size: 17px; line-height: 22px; font-weight: 600; }
  .hint { display: flex; gap: 10px; }
  .part { gap: 6px; }
  .part > h3 { margin: 6px 0 0; display: flex; align-items: center; gap: 10px; }

  label { display: flex; flex-direction: column; gap: 8px; font-weight: 600; }
  input:not([type='range']), select { width: 100%; min-width: 0; min-height: 52px; padding: 0 20px; border: 1px solid rgba(255, 255, 255, 0.3); border-radius: 26px; background: rgba(255, 255, 255, 0.08); font-size: 17px; font-weight: 500; }
  option { background: var(--sheet); }
  select { appearance: none; padding-inline-end: 48px; background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='20' height='20' viewBox='0 0 24 24' fill='none' stroke='white' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M6 9l6 6 6-6'/%3E%3C/svg%3E"); background-repeat: no-repeat; background-position: right 18px center; }
  input::placeholder { color: var(--soft); opacity: 1; }
  input[type='range'] { width: 100%; height: 44px; margin: 0; accent-color: var(--c-amber); cursor: pointer; }
  .stepper { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
  .value { font-size: 30px; font-weight: 700; text-align: center; font-variant-numeric: tabular-nums; }

  dialog { position: fixed; inset: auto 0 0; width: 100%; max-width: 520px; max-height: 92vh; max-height: 92dvh; margin: 0 auto; padding: 0; border: solid var(--line); border-width: 1px 0 0; border-radius: 34px 34px 0 0; background: var(--sheet); color: var(--text); overflow-y: auto; overscroll-behavior: contain; }
  dialog[open] { animation: up 0.32s cubic-bezier(0.2, 0.8, 0.2, 1); }
  dialog::backdrop { background: rgba(5, 6, 10, 0.7); }
  @media (min-width: 700px) and (min-height: 600px) { dialog { inset: 0; margin: auto; border-width: 1px; border-radius: 38px; } }
  .sheet { padding: 20px 18px calc(24px + env(safe-area-inset-bottom)); display: flex; flex-direction: column; gap: 16px; }
  .sheet > header { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
  .sheet > header h2 { flex: 1; }
  .list { display: flex; flex-direction: column; gap: 10px; }
  .list.tall { min-height: 52vh; }
  .stick { position: sticky; top: 0; z-index: 1; margin: -6px -18px; padding: 6px 18px; background: var(--sheet); }
  @keyframes up { from { transform: translateY(50%); opacity: 0; } }
  @media (prefers-reduced-motion: reduce) { dialog[open] { animation: none; } * { transition: none !important; } }
`;
