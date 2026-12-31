import { css } from 'lit';

// The look of the "Nordlicht" dashboard: always dark, soft light in the corners, large round shapes.
export const styles = css`
  :host {
    --soft: cubic-bezier(0.22, 1, 0.36, 1);
    --red: #f2948f;
    --light: #f0cf8a;
    --blue: #a9c8ec;
    --good: #a8d8bd;
    --warn: #f3b98a;
    --ink: #181b22;
    --card: rgba(20, 23, 31, 0.72);
    --dent: #ffffff14;
    --line: #ffffff17;
    --text: #f3f2ef;
    --quiet: #b6b8c1;
    --sheet: #191c24;
    --display: 'Segoe UI Variable Display', 'Segoe UI', Roboto, system-ui, -apple-system, sans-serif;
    display: block;
    position: relative;
    min-height: 100%;
    background: #0f1219;
    color: var(--text);
    color-scheme: dark;
    font: 15px/1.38 'Segoe UI Variable Text', 'Segoe UI', Roboto, system-ui, -apple-system, sans-serif;
    -webkit-font-smoothing: antialiased;
  }
  * { box-sizing: border-box; margin: 0; min-width: 0; -webkit-tap-highlight-color: transparent; }
  h1, h2 { font-family: var(--display); font-weight: 600; letter-spacing: -0.015em; overflow-wrap: anywhere; text-wrap: balance; }
  h1 { font-size: 30px; line-height: 1.12; }
  b { font-weight: 600; }
  small { font-size: 13.5px; color: var(--quiet); }
  .icon { width: 22px; height: 22px; flex: none; display: block; fill: none; stroke: currentColor; stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round; }

  button, input, select { font: inherit; color: inherit; }
  button { background: none; border: 0; padding: 0; text-align: start; cursor: pointer; touch-action: manipulation; transition: background 0.3s, color 0.3s, opacity 0.3s, transform 0.35s var(--soft); }
  button:not(:disabled):active { transform: scale(0.97); }
  button:disabled { cursor: default; }
  :focus-visible { outline: 2px solid #fff; outline-offset: 3px; }
  /* On drawings browsers show a frame after a tap as well, not only with the keyboard. */
  .plan:focus:not(:focus-visible), .spot:focus:not(:focus-visible) { outline: 0; }

  .sky { position: absolute; inset: 0; overflow: clip; pointer-events: none; }
  .sky > div { position: sticky; top: 0; height: min(100%, 100vh); background: radial-gradient(90% 60% at 12% -5%, #2b3a52, transparent 65%), radial-gradient(80% 60% at 95% 12%, #3a3150, transparent 62%); }

  .app { position: relative; max-width: 600px; margin: 0 auto; padding: 26px 16px calc(40px + env(safe-area-inset-bottom)); min-height: calc(100vh - var(--safe-area-inset-top, 0px)); min-height: calc(100dvh - var(--safe-area-inset-top, 0px)); animation: appear 0.3s; }
  .app > * { animation: rise 0.55s var(--soft) backwards; }
  .app > :nth-child(2) { animation-delay: 0.03s; }
  .app > :nth-child(3) { animation-delay: 0.06s; }
  .app > :nth-child(4) { animation-delay: 0.09s; }
  .app > :nth-child(n + 5) { animation-delay: 0.12s; }
  .app > .hero { animation: none; }
  .app h2 { font-size: 17px; margin: 28px 0 12px 6px; }
  .head { display: flex; align-items: center; gap: 12px; margin-bottom: 20px; }
  .head > div { flex: 1; }
  .round { width: 46px; height: 46px; border-radius: 50%; display: grid; place-items: center; background: var(--dent); flex: none; }
  .round:disabled { opacity: 0.4; }
  .round.ok, .pill.ok { background: var(--good); color: var(--ink); opacity: 1; }
  .ok path { stroke-dasharray: 30; animation: draw 0.45s var(--soft); }

  .card { background: var(--card); border-radius: 34px; border: 1px solid var(--line); overflow: hidden; width: 100%; }
  .card + .card, .note, section > .pill, .app > .pill { margin-top: 12px; }
  .pad { padding: 18px 20px; }
  .list > * { display: flex; align-items: center; gap: 13px; width: 100%; padding: 11px 14px 11px 16px; min-height: 66px; }
  .list > * + * { border-top: 1px solid var(--line); }
  .list > .thin { min-height: 52px; padding-inline-end: 20px; }
  .list > .count { padding: 8px 10px 8px 18px; }
  .x { flex: 1; overflow-wrap: anywhere; }
  .x b, .x small { display: block; }
  .end { text-align: end; }
  .disc { width: 42px; height: 42px; border-radius: 50%; display: grid; place-items: center; flex: none; background: var(--dent); color: var(--ink); }
  .disc.plain { color: var(--text); }
  .disc.good { background: var(--good); }
  .disc.warn { background: var(--warn); }
  .disc.red { background: var(--red); }
  .disc.light { background: var(--light); }
  .disc.blue { background: var(--blue); }
  a { color: var(--text); }
  ol { padding-inline-start: 22px; display: grid; gap: 4px; font-size: 14.5px; }
  .last b { color: var(--red); }
  .foot { text-align: center; }
  .thirsty { color: var(--warn) !important; font-weight: 600; }

  .plant { display: flex; align-items: center; gap: 14px; padding: 11px 20px 11px 14px; }
  .plant + .plant { margin-top: 12px; }
  .plant .x { display: grid; gap: 3px; }
  .pot { width: 62px; height: 68px; flex: none; display: block; overflow: visible; }
  .leaves { transform-origin: 50px 78px; transition: transform 1s var(--soft), opacity 0.8s; }
  .limp .leaves { transform: rotate(5deg); opacity: 0.86; }
  .level { display: block; height: 6px; border-radius: 3px; background: #ffffff1f; overflow: hidden; margin-top: 6px; }
  .level i { display: block; height: 100%; border-radius: 3px; background: var(--blue); transition: width 0.9s var(--soft), background 0.6s; }
  .level i.low { background: var(--warn); }
  .hero { display: flex; align-items: center; gap: 20px; margin: 0 6px 16px; }
  .hero .pot { width: 120px; height: 132px; }
  .number { font: 400 38px/1.15 var(--display); letter-spacing: -0.02em; font-variant-numeric: tabular-nums; }
  .number small { font-size: 0.55em; }
  .hero > div > small { display: block; }

  .pill { border-radius: 99px; min-height: 44px; padding: 10px 18px; font-weight: 600; font-size: 14.5px; line-height: 1.25; background: var(--dent); display: flex; align-items: center; justify-content: center; gap: 9px; text-align: center; }
  .pill.main, .pill[aria-pressed='true'] { background: var(--text); color: var(--ink); }
  .pill.wide { width: 100%; min-height: 54px; font-size: 16px; }
  .pill:disabled:not(.ok) { opacity: 0.45; }
  .pill.danger { background: var(--red); color: var(--ink); }

  .note { display: flex; gap: 13px; align-items: center; padding: 13px 18px 13px 13px; border-radius: 32px; background: var(--dent); min-height: 68px; width: 100%; }
  .verdict { min-height: 78px; margin: 0; }
  .center { min-height: 74vh; display: flex; flex-direction: column; justify-content: center; align-items: center; text-align: center; gap: 14px; }
  .center p { color: var(--quiet); font-size: 17px; max-width: 30ch; }
  .center .pot { width: 92px; height: 102px; }
  .center .pill { max-width: 340px; margin-top: 14px; }
  .three { display: flex; align-items: flex-end; margin-bottom: 8px; }
  .calm { color: var(--quiet); }

  .year { height: 112px; display: grid; grid-template-columns: repeat(12, 1fr); gap: 6px; align-items: end; position: relative; margin-top: 14px; }
  .year i { display: block; border-radius: 5px 5px 2px 2px; background: color-mix(in srgb, var(--light) 62%, var(--sheet)); min-height: 3px; transition: height 0.7s var(--soft), background 0.5s; }
  .year i.low { background: #ffffff40; }
  .year u { position: absolute; inset-inline: 0; border-top: 2px dashed var(--text); transition: bottom 0.7s var(--soft); }
  .months { display: grid; grid-template-columns: repeat(12, 1fr); gap: 6px; text-align: center; margin: 5px 0 10px; }

  dialog { position: fixed; inset: auto 0 0; width: 100%; max-width: 520px; max-height: 95vh; max-height: 95dvh; margin: 0 auto; padding: 0; border: 0; border-top: 1px solid #ffffff2b; border-radius: 40px 40px 0 0; background: var(--sheet); color: var(--text); overflow: hidden auto; overscroll-behavior: contain; scrollbar-width: none; outline: 0; box-shadow: 0 180px var(--sheet), 0 360px var(--sheet); }
  dialog[open] { animation: up 0.5s var(--soft); }
  dialog::backdrop { background: #07080cb8; animation: appear 0.35s; }
  .sheet { padding: 0 16px calc(24px + env(safe-area-inset-bottom)); }
  .sheet header { position: sticky; top: 0; z-index: 2; background: var(--sheet); margin: 0 -16px; padding: 16px 16px 6px; display: grid; gap: 12px; }
  .bar { display: flex; align-items: center; justify-content: space-between; gap: 14px; }
  .way { flex: 1; height: 5px; border-radius: 3px; background: #ffffff1f; }
  .way i { display: block; height: 100%; border-radius: 3px; background: var(--text); transition: width 0.6s var(--soft); }
  .way.big { height: 10px; border-radius: 5px; }
  .way.big i { border-radius: 5px; background: var(--light); }
  .title, .inside { display: grid; gap: 14px; align-content: start; animation: slide 0.42s var(--soft); }
  .title { gap: 10px; }
  .title h2 { font-size: 24px; line-height: 1.15; padding: 0 4px; outline: 0; }
  .once { justify-self: start; padding: 5px 13px; border-radius: 99px; background: color-mix(in srgb, var(--good) 22%, transparent); color: var(--good); font-weight: 600; font-size: 13.5px; }
  .inside { padding-top: 8px; }
  .inside > p, .inside > small { padding: 0 4px; color: var(--quiet); }
  /* Two steps with the same plan: it must not jump between them. */
  .inside > .steady { min-height: 4.2em; }
  .inside > .says { min-height: 2.8em; }
  .inside > .note { margin: 0; }
  .inside > .error { color: var(--red); font-weight: 600; }
  .tall { min-height: 60vh; align-content: start; }

  .pick { display: grid; gap: 9px; }
  .pick button { display: flex; align-items: center; gap: 13px; min-height: 64px; padding: 10px 18px 10px 11px; border-radius: 32px; background: var(--dent); }
  .pick button:disabled { opacity: 0.45; }
  .pick button[aria-pressed='true'] { background: var(--text); color: var(--ink); }
  .pick [aria-pressed='true'] small { color: #4b4f5a; }
  .pick [aria-pressed='true'] .disc { background: var(--ink); color: var(--text); }
  .pick em { display: block; font-style: normal; font-size: 13px; font-weight: 600; color: var(--good); }
  .pick.two { grid-template-columns: 1fr 1fr; }
  .pick.two > :last-child:nth-child(odd) { grid-column: 1 / -1; }
  .pick .pot { width: 54px; height: 60px; margin: -4px 0; }
  .pictures { display: grid; grid-template-columns: repeat(4, 1fr); gap: 9px; }
  .pictures button { display: grid; place-items: center; padding: 10px 4px; border-radius: 28px; background: var(--dent); }
  .pictures .pot { width: 54px; height: 60px; }
  .pictures [aria-pressed='true'] { background: #ffffff2e; box-shadow: inset 0 0 0 2px var(--text); }

  input, select { width: 100%; height: 52px; border-radius: 26px; border: 1px solid var(--line); background: var(--dent); padding: 0 20px; font-size: 16px; }
  input::placeholder { color: var(--quiet); opacity: 1; }
  input[type='range'] { height: 44px; padding: 0; border: 0; background: none; accent-color: var(--light); cursor: pointer; }
  option { background: var(--sheet); }
  select { appearance: none; padding-inline-end: 48px; background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='20' height='20' viewBox='0 0 24 24' fill='none' stroke='white' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M6 9l6 6 6-6'/%3E%3C/svg%3E"); background-repeat: no-repeat; background-position: right 18px center; }
  .field { display: grid; gap: 8px; }
  .field > b { padding: 0 4px; }
  .pair { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
  .ideas { display: flex; flex-wrap: wrap; gap: 8px; }
  .ideas .pill { padding: 8px 15px; }
  /* Below the header with its one line of title. */
  .stick { position: sticky; top: 104px; z-index: 1; background: var(--sheet); padding: 4px 0 6px; margin: -4px 0 -6px; }
  .big { font: 400 38px/1.15 var(--display); text-align: center; font-variant-numeric: tabular-nums; }
  .big-time { height: 78px; border-radius: 34px; font: 400 40px/1 var(--display); text-align: center; letter-spacing: 0.01em; font-variant-numeric: tabular-nums; }

  .plan { width: 100%; height: auto; display: block; border-radius: 20px; }
  .plan.live { cursor: pointer; touch-action: manipulation; }
  .plan rect { transition: fill 0.4s, opacity 0.4s; }
  .plan text { font: 600 13px 'Segoe UI', Roboto, system-ui, sans-serif; fill: var(--quiet); }
  .plan.small text { font-size: 30px; }
  .plan .here { fill: var(--text); }
  .spot { cursor: pointer; }
  .spot:focus-visible { outline-offset: -8px; }
  .window { animation: appear 0.4s; }
  .wall { fill: #ffffff2e; }
  .wall.aim { fill: var(--blue); }
  .door[role] { cursor: grab; touch-action: none; outline: 0; }
  .door[role]:active { cursor: grabbing; }
  .door:focus-visible .grip { stroke: var(--text); stroke-width: 2; }
  .door.glide, .door.glide text { transition: transform 0.22s var(--soft); }
  .plan .door text { fill: var(--text); font-size: 14px; user-select: none; }
  .gap { fill: var(--sheet); }
  .leaf { fill: none; stroke: var(--blue); stroke-width: 5; stroke-linecap: round; }
  .swing { fill: color-mix(in srgb, var(--blue) 22%, transparent); stroke: var(--blue); stroke-width: 1.5; stroke-dasharray: 3 4; }
  .loose { animation: nudge 2.2s ease-in-out infinite; }
  .door:active .loose { animation: none; }
  .facing { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; align-items: center; }
  .rose { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; }
  .rose button { height: 50px; border-radius: 25px; background: var(--dent); text-align: center; font-weight: 600; }
  .rose [aria-pressed='true'] { background: var(--text); color: var(--ink); }
  .rose span { display: grid; place-items: center; color: var(--red); transition: transform 0.5s var(--soft); }
  .hold { display: grid; grid-template-columns: 132px 1fr; gap: 16px; align-items: center; color: var(--quiet); }
  .pin { transition: transform 0.5s var(--soft); }
  input[type='file'] { position: absolute; width: 1px; height: 1px; padding: 0; border: 0; opacity: 0; }
  label:has([type='file']) { position: relative; cursor: pointer; }
  label:has([type='file']:focus-visible) { outline: 2px solid #fff; outline-offset: 3px; }
  .take { display: flex; align-items: center; gap: 15px; width: 100%; min-height: 88px; padding: 14px 20px 14px 14px; border-radius: 34px; background: var(--text); color: var(--ink); }
  .take small { color: #4b4f5a; }
  .take .disc { width: 58px; height: 58px; background: var(--ink); color: var(--text); }
  .take .icon { width: 28px; height: 28px; }
  .who { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin: -6px 0; font-size: 14px; }
  .who button { min-height: 44px; padding: 0 4px; font-weight: 600; color: var(--text); text-decoration: underline; text-underline-offset: 3px; flex: none; }
  .or { display: flex; align-items: center; gap: 12px; color: var(--quiet); font-size: 14px; }
  .or::before, .or::after { content: ''; flex: 1; border-top: 1px solid var(--line); }
  .shot { position: relative; height: 300px; border-radius: 30px; overflow: hidden; background: var(--dent); }
  /* While it compares, the plants to choose from matter more. */
  .shot:not(:has(i)) { height: 190px; }
  .shot img, .mine { width: 100%; height: 100%; object-fit: cover; display: block; }
  .shot i { position: absolute; inset: 0 0 auto; height: 90px; background: linear-gradient(transparent, #ffffff3d); border-bottom: 2px solid #fff; animation: read 1.5s ease-in-out infinite alternate; }
  @keyframes read { from { transform: translateY(-90px); } to { transform: translateY(210px); } }
  .hit { display: flex; align-items: center; gap: 18px; }
  .hit .pot { width: 150px; height: 165px; }
  .hit .x { display: grid; gap: 8px; }
  .mine { width: 84px; height: 84px; border-radius: 24px; flex: none; }
  .sure { color: var(--good); font-weight: 600; }
  .scene { width: 100%; height: 130px; display: block; }
  .stage { display: grid; place-items: center; }
  .stage .pot { width: 130px; height: 143px; }

  .seg { position: relative; isolation: isolate; display: flex; background: var(--dent); border-radius: 26px; padding: 4px; }
  .seg::before { content: ''; position: absolute; z-index: -1; inset: 4px auto 4px 4px; width: calc((100% - 8px) / var(--n)); border-radius: 22px; background: var(--text); transform: translateX(calc(100% * var(--i))); transition: transform 0.45s var(--soft), width 0.45s var(--soft); }
  .seg button { flex: 1 1 0; min-height: 44px; border-radius: 22px; text-align: center; color: var(--quiet); font-size: 14.5px; line-height: 1.15; }
  .seg.tight button { font-size: 13px; }
  .seg [aria-pressed='true'] { color: var(--ink); font-weight: 600; }
  @media (max-width: 400px) { .seg.tight button { font-size: 12px; letter-spacing: -0.01em; } }
  .days { display: grid; grid-template-columns: repeat(7, 1fr); gap: 5px; }
  .days button { height: 44px; border-radius: 22px; background: var(--dent); text-align: center; font-weight: 600; font-size: 14px; }
  .days [aria-pressed='true'] { background: var(--text); color: var(--ink); }
  .switch { width: 54px; height: 32px; border-radius: 16px; background: #ffffff2e; position: relative; flex: none; transition: background 0.35s; }
  .switch::after { content: ''; position: absolute; inset: 4px auto 4px 4px; width: 24px; border-radius: 50%; background: var(--text); transition: transform 0.4s var(--soft), background 0.35s; }
  [aria-checked='true'] .switch { background: var(--good); }
  [aria-checked='true'] .switch::after { transform: translateX(22px); background: var(--ink); }
  .counter { display: flex; align-items: center; gap: 4px; }
  .counter span { min-width: 82px; text-align: center; font-weight: 600; }
  .counter .round { width: 44px; height: 44px; }
  .part { display: grid; grid-template-columns: 42px minmax(0, 1fr); gap: 4px 13px; }
  .part .disc { grid-row: 1 / span 9; }
  .part p { color: var(--quiet); }

  @media (hover: hover) {
    .round:hover, .pill:not(.main, .danger, .ok, [aria-pressed='true'], :disabled):hover, .days button:not([aria-pressed='true']):hover { background: #ffffff24; }
    .list > button:hover { background: #ffffff08; }
    .pick button:not([aria-pressed='true'], :disabled):hover { background: #ffffff20; }
    .plant:hover { background: rgba(32, 36, 47, 0.8); }
  }
  @keyframes up { from { transform: translateY(100%); } }
  @keyframes nudge { 50% { transform: translateY(-7px); } }
  @keyframes rise { from { transform: translateY(16px); opacity: 0; } }
  @keyframes appear { from { opacity: 0; } }
  @keyframes slide { from { transform: translateX(var(--dx, 0)); opacity: 0; } }
  @keyframes draw { from { stroke-dashoffset: 30; } }
  @media (prefers-reduced-motion: reduce) { *, *::before, *::after, dialog::backdrop { transition: none !important; animation: none !important; } }
`;
