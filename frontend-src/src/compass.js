import { LitElement, css, html, nothing } from 'lit';
import { headingOf, steadier } from './model.js';

const EVENT = 'ondeviceorientationabsolute' in window ? 'deviceorientationabsolute' : 'deviceorientation';
const PATIENCE = 4000;

const mobile = () => matchMedia('(pointer: coarse)').matches;

/** Browsers tell the direction only on phones and tablets, and only over a safe connection. */
export const hasCompass = () => window.isSecureContext && 'DeviceOrientationEvent' in window && mobile();

/** A phone could measure if the page came over https. Without that an iPhone refuses and does not even ask. */
export const needsHttps = () => !window.isSecureContext && mobile();

/**
 * iPhones and new browsers ask first, and only while a tap is being handled. False: the answer was no. An iPhone
 * remembers that until its app is started again, and gives it by itself to a page inside a page of somebody else.
 */
export async function askForCompass() {
  try {
    return (await window.DeviceOrientationEvent.requestPermission?.()) !== 'denied';
  } catch {
    // Not every app around a browser can ask. The compass finds out by itself whether values come.
    return true;
  }
}

// The compass of the phone. Tells its page `heading` whenever one of the eight directions is reached, or null.
class BlattwerkCompass extends LitElement {
  static properties = { t: { attribute: false }, _heading: { state: true }, _tilted: { state: true } };

  static styles = css`
    :host { display: grid; justify-items: center; gap: 12px; color: var(--text); }
    .dial { position: relative; width: 236px; height: 236px; margin-top: 12px; border-radius: 50%; background: var(--dent); display: grid; place-items: center; text-align: center; }
    .dial > i { position: absolute; top: -9px; left: 50%; width: 5px; height: 28px; margin-left: -2.5px; border-radius: 3px; background: var(--red); }
    .ring { position: absolute; inset: 0; }
    .ring b { position: absolute; inset: 0; padding-top: 20px; font-weight: 600; color: var(--quiet); }
    strong { display: block; font: 400 42px/1.1 var(--display); font-variant-numeric: tabular-nums; }
    small { font-size: 14.5px; color: var(--quiet); text-align: center; }
  `;

  constructor() {
    super();
    this._heading = null;
    this._listen = (event) => this._read(event);
  }

  connectedCallback() {
    super.connectedCallback();
    window.addEventListener(EVENT, this._listen);
    this._timer = setTimeout(() => this._heading === null && this._tell(null), PATIENCE);
  }

  disconnectedCallback() {
    super.disconnectedCallback();
    window.removeEventListener(EVENT, this._listen);
    clearTimeout(this._timer);
  }

  _read(event) {
    const heading = headingOf(event, screen.orientation?.angle ?? 0);
    if (heading === null) return;
    this._heading = steadier(this._heading, heading);
    this._tilted = Math.abs(event.beta ?? 0) > 40 || Math.abs(event.gamma ?? 0) > 40;
    this._tell((Math.round(this._heading / 45) % 8) * 45);
  }

  _tell(heading) {
    if (this._told === heading) return;
    this._told = heading;
    this.dispatchEvent(new CustomEvent('heading', { detail: heading }));
  }

  render() {
    const { t, _heading: heading } = this;
    return html`<div class="dial">
        <div class="ring" aria-hidden="true" style="transform:rotate(${-(heading ?? 0)}deg)">${t.short.map((name, n) => html`<b style="transform:rotate(${n * 45}deg)">${name}</b>`)}</div>
        <div>${heading === null ? html`<small>${t.compassWait}</small>` : html`<strong>${Math.round(heading) % 360}°</strong><small aria-live="polite">${t.directions[Math.round(heading / 45) % 8]}</small>`}</div><i></i>
      </div>${this._tilted ? html`<small role="status">${t.compassFlat}</small>` : nothing}`;
  }
}

if (!customElements.get('blattwerk-compass')) customElements.define('blattwerk-compass', BlattwerkCompass);
