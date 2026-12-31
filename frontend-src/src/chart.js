import { LitElement, css, html, nothing, svg } from 'lit';
import { chartPieces } from './model.js';

const HEIGHT = 190;
const LEFT = 48;
const RIGHT = 12;
const TOP = 14;
const BOTTOM = 28;

// The moisture of the last two weeks with the limit as a dashed line.
class BlattwerkChart extends LitElement {
  static properties = {
    history: { attribute: false },
    threshold: { type: Number },
    t: { attribute: false },
    language: {},
    label: {},
    _width: { state: true },
    _at: { state: true },
  };

  static styles = css`
    :host { display: block; position: relative; touch-action: pan-y; }
    svg { display: block; width: 100%; height: ${HEIGHT}px; }
    text { fill: var(--quiet); font: 14px var(--ha-font-family-body, 'Segoe UI', system-ui, sans-serif); font-variant-numeric: tabular-nums; }
    .grid { stroke: rgba(255, 255, 255, 0.14); }
    .limit { stroke: var(--light); stroke-width: 2; stroke-dasharray: 3 6; }
    .line { fill: none; stroke: var(--blue); stroke-width: 2.5; stroke-linejoin: round; stroke-linecap: round; }
    .cross { stroke: rgba(255, 255, 255, 0.5); }
    .dot { fill: #fff; stroke: var(--ink); stroke-width: 2; }
    .tip { position: absolute; top: 0; transform: translateX(-50%); padding: 4px 12px; border-radius: 14px; background: color-mix(in srgb, var(--sheet) 88%, #fff); border: 1px solid rgba(255, 255, 255, 0.16); font-size: 14px; white-space: nowrap; pointer-events: none; }
    .tip b { font-size: 15px; }
  `;

  constructor() {
    super();
    this._resize = new ResizeObserver(([entry]) => {
      this._width = Math.round(entry.contentRect.width);
    });
  }

  connectedCallback() {
    super.connectedCallback();
    this._resize.observe(this);
  }

  disconnectedCallback() {
    super.disconnectedCallback();
    this._resize.disconnect();
  }

  _format(ts, options) {
    return new Date(ts * 1000).toLocaleString(this.language, options);
  }

  _move(event) {
    const x = event.clientX - this.getBoundingClientRect().left;
    let best = null;
    for (const point of this._pieces.flat()) if (!best || Math.abs(this._x(point[0]) - x) < Math.abs(this._x(best[0]) - x)) best = point;
    this._at = best;
  }

  render() {
    const width = this._width;
    if (!width) return nothing;
    const now = Date.now() / 1000;
    this._pieces = chartPieces(this.history, now);
    const points = this._pieces.flat();
    if (!points.length) return nothing;
    // At least a day wide, so that the first hours are not blown up.
    const start = Math.min(points[0][0], now - 86400);
    this._x = (ts) => LEFT + ((ts - start) / (now - start)) * (width - LEFT - RIGHT);
    const y = (value) => TOP + ((100 - value) / 100) * (HEIGHT - TOP - BOTTOM);
    const path = (piece) => piece.map(([ts, value], i) => `${i ? 'L' : 'M'}${this._x(ts).toFixed(1)} ${y(value).toFixed(1)}`).join('') + (piece.length === 1 ? 'h0' : '');
    const last = this._at ?? points.at(-1);
    const at = this._at;
    const day = now - start > 172800 ? { day: 'numeric', month: 'short' } : { weekday: 'short', hour: '2-digit', minute: '2-digit' };
    return html`
      <svg role="img" aria-label=${this.label} @pointermove=${this._move} @pointerdown=${this._move} @pointerleave=${() => { this._at = null; }}>
        <rect width="100%" height="100%" fill="transparent"></rect>
        ${[100, 50, 0].map((value) => svg`<line class="grid" x1=${LEFT} x2=${width - RIGHT} y1=${y(value)} y2=${y(value)}></line><text x=${LEFT - 8} y=${y(value) + 5} text-anchor="end">${value} %</text>`)}
        <line class="limit" x1=${LEFT} x2=${width - RIGHT} y1=${y(this.threshold)} y2=${y(this.threshold)}></line>
        ${this._pieces.map((piece) => svg`<path class="line" d=${path(piece)}></path>`)}
        ${at ? svg`<line class="cross" x1=${this._x(at[0])} x2=${this._x(at[0])} y1=${TOP} y2=${HEIGHT - BOTTOM}></line>` : nothing}
        <circle class="dot" cx=${this._x(last[0])} cy=${y(last[1])} r="6"></circle>
        <text x=${LEFT} y=${HEIGHT - 6}>${this._format(start, day)}</text>
        <text x=${width - RIGHT} y=${HEIGHT - 6} text-anchor="end">${this.t.now}</text>
      </svg>
      ${at ? html`<div class="tip" style="left:${Math.min(width - 95, Math.max(95, this._x(at[0])))}px"><b>${Math.round(at[1])} %</b> ${this._format(at[0], { weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })}</div>` : nothing}`;
  }
}

if (!customElements.get('blattwerk-chart')) customElements.define('blattwerk-chart', BlattwerkChart);
