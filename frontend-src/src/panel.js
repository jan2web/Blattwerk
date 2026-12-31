import { LitElement, html, nothing } from 'lit';
import { keyed } from 'lit/directives/keyed.js';
import { repeat } from 'lit/directives/repeat.js';
import './chart.js';
import './compass.js';
import { disc, icon } from './icons.js';
import { findLook, looks, USUAL } from './looks.js';
import { byRoom, careGroups, daysHere, daysUntil, degrees, fromDoor, joined, nearestWindow, away, upcoming, warmthOf, warnings, windowAt } from './model.js';
import { calm, fly, glide, leave, rowsAfter, rowsBefore } from './motion.js';
import { pictureOf, pot } from './pictures.js';
import { year } from './plan.js';
import { Sheets } from './sheets.js';
import { isGerman, strings } from './strings.js';
import { styles } from './styles.js';

const CALIBRATE_FOR = 6 * 3600;
const TASK_ICONS = { feed: 'feed', prune: 'cut', repot: 'pot', dust: 'wipe', rest: 'rest' };
const WARN_ICONS = { hot: ['warmth', 'red'], cold: ['cold', 'blue'], cool: ['cold', 'blue'], damp: ['air', 'blue'], dry_air: ['air', 'warn'] };
// Shown until the dashboards are read, so that the page does not change its colours while it opens.
const LAST_LOOK = 'blattwerk:look';
// Behind the plants in the colourful look.
const TILES = ['#ffd900', '#54c4ff', '#ff8fc7', '#b18cff'];
const VERDICTS = { perfect: ['check', 'good'], good: ['check', 'good'], much_sun: ['sun', 'warn'], burning: ['sun', 'red'], dark: ['cloud', 'warn'], too_dark: ['cloud', 'red'] };

class BlattwerkPanel extends Sheets(LitElement) {
  static styles = [styles, looks];
  static properties = {
    hass: { attribute: false },
    narrow: { type: Boolean },
    route: { attribute: false },
    panel: { attribute: false },
    _data: { state: true },
    _catalog: { state: true },
    _failed: { state: true },
    _history: { state: true },
    // The open sheet: { step, back, ... } or null.
    _sheet: { state: true },
    _busy: { state: true },
    // The look of the Nordlicht dashboard, null if there is none.
    _nordlicht: { state: true },
  };

  constructor() {
    super();
    this._sheet = null;
    try {
      this._last = localStorage.getItem(LAST_LOOK);
    } catch {
      // Not allowed to remember anything.
    }
    // Light for every place, by windows and need. It takes a moment to calculate.
    this._grids = new Map();
  }

  connectedCallback() {
    super.connectedCallback();
    if (this.hass) this._subscribe();
    // "Tomorrow" turns into "now" while the page is open.
    this._minute = setInterval(() => this.requestUpdate(), 60000);
  }

  disconnectedCallback() {
    super.disconnectedCallback();
    clearInterval(this._minute);
    this._sheet = null;
    this._unsubscribe?.then((stop) => stop?.()).catch(() => {});
    this._unsubscribe = null;
  }

  shouldUpdate(changed) {
    // Home Assistant sets `hass` on every state change. Only a few parts matter here.
    if (changed.size > 1 || !changed.has('hass')) return true;
    const before = changed.get('hass');
    return !before || ['language', 'areas', 'user'].some((part) => before[part] !== this.hass[part]);
  }

  willUpdate(changed) {
    if (changed.has('hass') && this.isConnected && !this._unsubscribe) this._subscribe();
    this.t = strings(this.hass?.language);
    this.lang = isGerman(this.hass?.language) ? 'de' : 'en';
    this.admin = Boolean(this.hass?.user?.is_admin);
    if (this._sheet?.plant && this._data && !this._plantOf(this._sheet.plant)) this._sheet = null;
    this._wear();
  }

  // The look that was chosen, else the one of Nordlicht.
  _wear() {
    const known = this._data && (this._data.look || this._nordlicht !== undefined);
    const look = (known ? this._data.look ?? this._nordlicht : this._last) || USUAL;
    this.setAttribute('look', look);
    if (!known || look === this._last) return;
    this._last = look;
    try {
      localStorage.setItem(LAST_LOOK, look);
    } catch {
      // Then the page finds it out again next time.
    }
  }

  // What was on the page before, so that it can glide to its new place.
  update(changed) {
    const root = this.renderRoot;
    const view = this._view();
    const app = root.querySelector('.app');
    const moved = app && this._shown !== view;
    if (moved && this._shown === 'home') this._scrolled = scrollY;
    const picture = moved && !calm() ? root.querySelector(view === 'home' ? '.hero .pot' : `[data-k="p-${CSS.escape(view)}"] .pot`)?.getBoundingClientRect() : null;
    const rows = app && !moved ? rowsBefore(app) : null;
    const dialog = root.querySelector('dialog');
    const step = this._sheet?.step;
    const height = dialog?.open ? dialog.offsetHeight : 0;
    if (dialog) dialog.style.setProperty('--dx', height && step !== this._step ? (this._backwards ? '-32px' : '32px') : '0px');

    super.update(changed);

    if (moved) {
      scrollTo(0, view === 'home' ? this._scrolled ?? 0 : 0);
      if (picture) fly(root.querySelector(view === 'home' ? `[data-k="p-${CSS.escape(this._shown)}"] .pot` : '.hero .pot'), picture);
    } else rowsAfter(root.querySelector('.app'), rows);
    this._shown = view;

    const sheet = root.querySelector('dialog');
    if (!sheet) return;
    if (this._sheet && !sheet.open) sheet.showModal();
    else if (!this._sheet && sheet.open) sheet.close();
    if (this._sheet && step !== this._step) {
      sheet.scrollTop = 0;
      root.querySelector('#sheet-title')?.focus({ preventScroll: true });
    }
    if (this._sheet && height) glide(sheet, height);
    this._step = step;
    this._backwards = false;
  }

  updated() {
    this._loadHistory();
  }

  _subscribe() {
    this._unsubscribe = this.hass.connection.subscribeMessage(
      (data) => {
        this._data = data;
        this._failed = false;
      },
      { type: 'blattwerk/subscribe' },
    );
    const failed = () => {
      this._failed = true;
    };
    this._unsubscribe.catch(failed);
    findLook(this.hass).then((look) => {
      this._nordlicht = look;
    });
    this._call('catalog').then((catalog) => {
      this._species = new Map(catalog.species.map((entry) => [entry.id, entry]));
      this._catalog = catalog;
    }, failed);
  }

  // Loaded when a plant is opened and again when its moisture changed.
  async _loadHistory() {
    const plant = this._open;
    const wanted = plant?.calibrated ? `${plant.id} ${plant.moisture} ${plant.threshold}` : null;
    if (this._historyOf === wanted) return;
    const same = wanted && this._historyOf?.startsWith(plant.id);
    this._historyOf = wanted;
    if (!same) this._history = null;
    if (!wanted) return;
    try {
      const history = await this._call('history', { plant: plant.id });
      if (this._historyOf === wanted) this._history = history;
    } catch {
      // The plant is gone, the page follows on its own.
    }
  }

  /** Light and verdict for every place of a room. Undefined until it is calculated. */
  _grid(windows, need, area_id = null) {
    const room = this._data.rooms[area_id];
    const key = [need, windows.join(';'), room?.light?.at, room?.light?.share].join(' ');
    if (!this._grids.has(key)) {
      this._grids.set(key, null);
      this._call('light', { windows, light: need, area_id }).then(
        (grid) => {
          this._grids.set(key, grid);
          this.requestUpdate();
        },
        () => this._grids.delete(key),
      );
    }
    return this._grids.get(key) ?? undefined;
  }

  // --- Small helpers

  _call(command, data) {
    return this.hass.callWS({ type: 'blattwerk/' + command, ...data });
  }

  _error(error) {
    return this.t.errors[error?.code] || this.t.errors.other;
  }

  _toast(message) {
    this.dispatchEvent(new CustomEvent('hass-notification', { detail: { message, duration: 3500 }, bubbles: true, composed: true }));
  }

  _plantOf(id) {
    return this._data?.plants.find((plant) => plant.id === id);
  }

  get _open() {
    const path = this.route?.path || '';
    return path.startsWith('/plant/') ? this._plantOf(decodeURIComponent(path.slice(7))) : undefined;
  }

  _view() {
    return this._data && this._catalog ? this._open?.id ?? 'home' : undefined;
  }

  _go(id, replace = false) {
    // Part of the address, so that the back gesture returns to the list.
    history[replace ? 'replaceState' : 'pushState'](null, '', this.route.prefix + (id ? '/plant/' + encodeURIComponent(id) : ''));
    window.dispatchEvent(new CustomEvent('location-changed', { detail: { replace } }));
  }

  // Runs one change. The sheet stays open with a message if it is refused.
  async _do(action) {
    if (this._busy) return false;
    this._busy = true;
    try {
      await action();
      return true;
    } catch (error) {
      if (this._sheet) this._sheet = { ...this._sheet, error: this._error(error) };
      else this._toast(this._error(error));
      return false;
    } finally {
      this._busy = false;
    }
  }

  async _shut() {
    const sheet = this._sheet;
    const dialog = this.renderRoot.querySelector('dialog');
    if (!sheet || !dialog?.open || this._leaving) return;
    this._leaving = true;
    const moves = await leave(dialog);
    if (this._sheet?.step === sheet.step) this._sheet = null;
    await this.updateComplete;
    moves.forEach((move) => move.cancel());
    this._leaving = false;
  }

  // The tick draws itself before the row folds away.
  async _tick(event, action) {
    const button = event.currentTarget;
    button.classList.add('ok');
    if (!calm()) await new Promise((resolve) => setTimeout(resolve, 380));
    if (!(await this._do(action))) button.classList.remove('ok');
  }

  async _water(plant, event) {
    const action = () => this._call('water', { plant: plant.id });
    if (event) return this._tick(event, action);
    if (await this._do(action)) this._toast(!plant.sensor ? this.t.toastWater(daysHere(plant)) : plant.calibrated ? this.t.toastMute : this.t.toastCalibrate);
    return undefined;
  }

  _care(event, task, plants) {
    return this._tick(event, async () => {
      await this._call('care', { items: plants.map((plant) => ({ plant: plant.id, task })) });
      if (task === 'repot') this._toast(plants.some((plant) => plant.sensor) ? this.t.savedRepot : this.t.saved);
    });
  }

  _picture(plant) {
    return plant.own?.picture ?? pictureOf(plant.species ?? '');
  }

  _need(plant) {
    return plant.own?.light ?? this._species.get(plant.species)?.light;
  }

  _roomName(area_id) {
    return this.hass.areas[area_id]?.name ?? this.t.noRoom;
  }

  _status(plant) {
    const { t } = this;
    if (plant.state === 'learning') return plant.calibrating_since ? t.stateLearning : t.stateFirst;
    if (plant.state === 'check') return t.stateCheck;
    if (plant.state === 'thirsty') return t.stateWater;
    return plant.next ? t.stateIn(daysUntil(plant.next)) : t.stateFine;
  }

  // "today, 14:30", in the language of the page.
  _when(date) {
    const days = daysUntil(`${date.getFullYear()}-${date.getMonth() + 1}-${date.getDate()}`);
    const time = date.toLocaleTimeString(this.lang, { hour: '2-digit', minute: '2-digit', hour12: false });
    if (Math.abs(days) <= 1) return `${new Intl.RelativeTimeFormat(this.lang, { numeric: 'auto' }).format(days, 'day')}, ${time}`;
    return date.toLocaleDateString(this.lang, { weekday: 'short', day: 'numeric', month: 'long' });
  }

  _dayName(days) {
    if (days < 2) return days < 1 ? this.t.today : this.t.tomorrow;
    if (days > 6) return this.t.inDays(days);
    const date = new Date();
    date.setDate(date.getDate() + days);
    return date.toLocaleDateString(this.lang, { weekday: 'long' });
  }

  _weekday(day, format = 'long') {
    // The 1st of January 2024 was a Monday.
    return new Date(2024, 0, 1 + day).toLocaleDateString(this.lang, { weekday: format });
  }

  _repeats({ kind, days, date, time }) {
    const { t } = this;
    const [y, m, d] = date.split('-').map(Number);
    const value = { once: () => new Date(y, m - 1, d).toLocaleDateString(this.lang, { weekday: 'long', day: 'numeric', month: 'long' }), daily: () => undefined, weekly: () => t.andList([...days].sort().map((day) => this._weekday(day))), monthly: () => d }[kind]();
    return t.repeatAt(kind === 'weekly' && days.length === 7 ? t.repeat.daily() : t.repeat[kind](value), time);
  }

  _percent(value) {
    return this.lang === 'de' ? `${value} %` : `${value}%`;
  }

  _degrees(celsius) {
    return degrees(celsius, this.hass.config?.unit_system?.temperature);
  }

  // "18 bis 24 °C", the unit only once.
  _range([low, high]) {
    return this.t.range(this._degrees(low).split(' ')[0], this._degrees(high));
  }

  /** "2,5 m vom Südfenster" */
  _placeName(windows, cell) {
    const { t } = this;
    if (!windows.length) return t.windowless;
    const at = windowAt(windows, cell);
    if (at) return t.atWindow(t.windowNames[at[1] / 45]);
    const near = nearestWindow(windows, cell);
    return t.fromWindow(t.windowNames[near[1] / 45], (Math.round(Math.hypot(...away(near, cell)) * 2) / 2).toLocaleString(this.lang));
  }

  _verdict({ windows, door = null }, cell, grid) {
    const { t } = this;
    if (!grid) return html`<div class="note verdict" role="status">${disc('sun')}<span class="x"><small>${t.counting}</small></span></div>`;
    const { kind, fits, winter } = grid.cells[cell];
    return html`<div class="note verdict" role="status">${disc(...VERDICTS[kind])}<span class="x"><b>${t.verdict[kind]}</b><small>${this._placeName(windows, cell)}${door === null ? '' : t.fromDoor(t.doorSides[fromDoor(door, cell)])}${fits && winter ? `. ${t.winterSlow}` : ''}</small></span></div>`;
  }

  // --- Views

  render() {
    const { t } = this;
    if (!this.hass) return nothing;
    const view = this._view();
    let page;
    if (!view) page = html`<div class="app"><div class="center"><p>${this._failed ? t.loadError : t.loading}</p></div></div>`;
    else if (this._open) page = this._viewPlant(this._open);
    else page = this._data.plants.length ? this._viewHome() : this._viewWelcome();
    return html`<div class="sky" aria-hidden="true"><div></div></div>
      ${keyed(view, page)}
      <dialog aria-labelledby="sheet-title" @cancel=${(e) => { e.preventDefault(); this._shut(); }} @click=${(e) => e.target === e.currentTarget && this._shut()}>
        ${view && this._sheet ? this._viewSheet(this._sheet) : nothing}
      </dialog>`;
  }

  _menu() {
    return this.narrow ? html`<button class="round" aria-label=${this.t.menu} @click=${() => this.dispatchEvent(new CustomEvent('hass-toggle-menu', { bubbles: true, composed: true }))}>${icon('menu')}</button>` : nothing;
  }

  _viewWelcome() {
    const { t } = this;
    return html`<div class="app">
      ${this.narrow ? html`<div class="head">${this._menu()}</div>` : nothing}
      <div class="center">
        <div class="three" aria-hidden="true">${pot('swords')}${pot('leaves')}${pot('bush')}</div>
        <h1>${t.welcome}</h1>
        <p>${this.admin ? t.welcomeText : t.welcomeGuest}</p>
        ${this.admin ? html`<button class="pill main wide" ?disabled=${this._busy} @click=${() => (this._data.house ? this._startAdd() : this._openTell(true))}>${t.welcomeGo}</button>` : nothing}
      </div>
    </div>`;
  }

  // One line of a list. With an action it is a button.
  _line(key, picture, title, sub, { action, end = nothing, thin = false } = {}) {
    const inside = html`${picture}<span class="x">${title ? html`<b>${title}</b>` : nothing}${sub ? html`<small>${sub}</small>` : nothing}</span>${action ? icon('go') : end}`;
    return { key, row: action ? html`<button data-k=${key} ?disabled=${this._busy} @click=${action}>${inside}</button>` : html`<div class=${thin ? 'thin' : ''} data-k=${key}>${inside}</div>` };
  }

  _list(lines, kind = '') {
    return html`<div class="card list ${kind}">${repeat(lines, (line) => line.key, (line) => line.row)}</div>`;
  }

  _done(what, action) {
    return html`<button class="round" aria-label=${this.t.markDone(what)} ?disabled=${this._busy} @click=${action}>${icon('check')}</button>`;
  }

  _warnLine({ key, kind, pot: inPot, area_id, value, plants }) {
    const { t } = this;
    const shown = kind === 'damp' || kind === 'dry_air' ? this._percent(value) : this._degrees(value);
    return this._line(`w-${key}`, disc(...WARN_ICONS[kind]), t.warn[kind](inPot ? t.inPot(plants[0].name) : this._roomName(area_id), shown), t.warnDo[kind](t.andList(plants.map((plant) => plant.name))));
  }

  _measuringLine() {
    const { t } = this;
    const measuring = this._data.measuring;
    const name = measuring && this._plantOf(measuring.plant)?.name;
    if (!name) return [];
    const action = this.admin ? () => this._openMeasuring() : undefined;
    if (measuring.state === 'running') return [this._line('measuring', disc('sun', 'light'), t.measuringRow(name), t.measuringRowSub(measuring.day), { action })];
    return this.admin ? [this._line('measured', disc('sun', 'light'), measuring.state === 'done' ? t.measuredRow(name) : t.measureFailed, t.measuredRowSub, { action })] : [];
  }

  _clock(iso) {
    return this.t.atTime(new Date(iso).toLocaleTimeString(this.lang, { hour: '2-digit', minute: '2-digit', hour12: false }));
  }

  // What the sensor noticed by itself: somebody watered, and it was enough.
  _noticedLine(plant) {
    const { t } = this;
    if (!plant.noticed?.enough) return [];
    const wrong = html`<button class="pill" ?disabled=${this._busy} @click=${() => this._do(() => this._call('not_watered', { plant: plant.id }))}>${t.noticedWrong}</button>`;
    return [this._line(`n-${plant.id}`, disc('check', 'good'), t.noticed(plant.name), t.noticedAt(this._clock(plant.noticed.at)), { end: wrong })];
  }

  _soakedLines(plant) {
    const { t } = this;
    if (plant.soaked === null) return [];
    const seen = html`<button class="pill wide" ?disabled=${this._busy} @click=${() => this._finish(() => this._call('soaked_seen', { plant: plant.id }), t.soakedLater)}>${t.soakedSeen}</button>`;
    return [
      this._line(`s-${plant.id}`, disc('alert', 'warn'), t.soaked(plant.name), t.soakedSub(plant.soaked)),
      { key: `s2-${plant.id}`, row: html`<div data-k="s2-${plant.id}"><ol class="x calm">${t.soakedDo.map((step) => html`<li>${step}</li>`)}</ol></div>` },
      { key: `s3-${plant.id}`, row: html`<div data-k="s3-${plant.id}">${seen}</div>` },
    ];
  }

  _todo() {
    const { t } = this;
    const { plants, reminders, house } = this._data;
    const water = (plant) => html`<button class="pill main" ?disabled=${this._busy} @click=${(e) => this._water(plant, e)}>${t.watered}</button>`;
    const lines = [];
    for (const plant of plants) {
      if (plant.state === 'thirsty') {
        const some = plant.noticed && !plant.noticed.enough;
        lines.push(some ? this._line(`g-${plant.id}`, disc('drop', 'blue'), t.moreWater(plant.name), t.moreWaterSub(this._clock(plant.noticed.at))) : this._line(`g-${plant.id}`, disc('drop', 'blue'), t.waterPlant(plant.name), this._roomName(plant.area_id), { end: water(plant) }));
      }
      if (plant.state === 'learning' && !plant.calibrating_since) lines.push(this._line(`f-${plant.id}`, disc('drop', 'blue'), t.firstWater(plant.name), t.firstWaterSub, { end: water(plant) }));
    }
    for (const plant of plants) if (plant.state === 'check') lines.push(this._line(`c-${plant.id}`, disc('sensor', 'warn'), t.checkSensor(plant.name), t.trouble[plant.trouble], { action: () => this._go(plant.id) }));
    for (const plant of plants) lines.push(...this._soakedLines(plant));
    lines.push(...warnings(plants, ['hot', 'cold', 'damp', 'dry_air']).map((warning) => this._warnLine(warning)));
    lines.push(...this._measuringLine());
    for (const reminder of reminders) {
      const plant = reminder.due && this._plantOf(reminder.plant);
      if (plant) lines.push(this._line(`e-${reminder.id}`, disc('bell', 'light'), reminder.text, t.yourReminder(plant.name), { end: this._done(reminder.text, (e) => this._tick(e, () => this._call('reminder_done', { reminder: reminder.id }))) }));
    }
    for (const { kind, task, plants: which } of careGroups(plants)) {
      const [title] = t.tasks[kind];
      lines.push(this._line(`t-${kind}`, disc(TASK_ICONS[task], 'good'), title, t.andList(which.map((plant) => plant.name)), { end: this._done(title, (e) => this._care(e, task, which)) }));
    }
    if (!lines.length) lines.push(this._line('nothing', disc('check', 'good'), t.allGood, t.allGoodSub));
    for (const plant of plants) lines.unshift(...this._noticedLine(plant));
    if (this.admin) {
      if (!house) lines.push(this._line('ask', disc('bell'), t.askTell, t.askTellSub, { action: () => this._openTell() }));
      const lost = plants.filter((plant) => plant.cell === null);
      if (lost.length) lines.push(this._line('lost', disc('spot'), t.noPlace, t.andList(lost.map((plant) => plant.name)), { action: () => this._openPlace(lost[0]) }));
    }
    return lines;
  }

  _viewHome() {
    const { t } = this;
    const { plants, reminders } = this._data;
    const dry = plants.filter((plant) => plant.state === 'thirsty').length;
    const wet = plants.filter((plant) => plant.soaked !== null).length;
    const next = upcoming(plants, reminders).slice(0, 4).map(({ key, days, plant, reminder }) => ({
      key,
      row: html`<div class="thin" data-k=${key}><span class="x">${reminder ? `${plant.name}: ${reminder.text}` : t.waterPlant(plant.name)}</span><small class="end">${this._dayName(days)}${reminder ? `, ${reminder.time}` : ''}</small></div>`,
    }));
    return html`<div class="app">
      <div class="head">
        ${this._menu()}
        <div><h1>Blattwerk</h1><small>${wet && !dry ? t.tooWet(wet) : t.needWater(dry)}</small></div>
        ${this.admin ? html`<button class="round" aria-label=${t.add} @click=${() => this._startAdd()}>${icon('plus')}</button>${this._dots()}` : nothing}
      </div>
      ${this._list(this._todo(), 'todo')}
      ${next.length ? html`<section data-k="next"><h2>${t.upcoming}</h2>${this._list(next)}</section>` : nothing}
      ${repeat(byRoom(plants, this.hass.areas, t.noRoom, this.lang), (room) => room.name, (room) => html`<section data-k="r-${room.name}"><h2>${room.name}</h2>
        ${repeat(room.plants, (plant) => plant.id, (plant) => this._viewCard(plant))}</section>`)}
    </div>`;
  }

  _dots(plant) {
    const { t } = this;
    return html`<button class="round" aria-haspopup="dialog" aria-label=${plant ? t.settingsOf(plant.name) : t.settings} @click=${() => this._openMenu(plant)}>${icon('more')}</button>`;
  }

  // The rows of the menu for the whole home.
  _settings() {
    const { t } = this;
    const { house, book, look, photo } = this._data;
    const row = (key, name, title, sub, open) => this._line(`s-${key}`, disc(name), title, sub, { action: () => this._fromMenu(open) });
    return { rows: [
      row('tell', 'bell', t.tellRow, house?.time && house.phones.length ? t.tellAt(house.time, house.phones.length) : t.tellNever, () => this._openTell()),
      ...(book ? [row('book', 'book', t.bookRow, t.bookRowSub, () => this._ask({ title: t.bookForget, text: t.bookForgetText, label: t.bookForgetGo, action: () => this._call('book_disconnect') }))] : []),
      row('camera', 'camera', t.photoBy, photo.by === 'ai' ? photo.name : photo.by === 'plantnet' ? t.photoPlantnet : photo.by === 'off' ? t.photoOff : t.photoNobody, () => this._openCamera()),
      row('look', 'look', t.look, look ? t.looks[look] : this._nordlicht ? t.lookNow(t.looks[this._nordlicht]) : t.lookAuto, () => this._next('look')),
    ] };
  }

  _tile(plant) {
    return `--tile:${TILES[this._data.plants.indexOf(plant) % TILES.length]}`;
  }

  _viewCard(plant) {
    const due = plant.state === 'thirsty';
    return html`<button class="card plant" style=${this._tile(plant)} data-k="p-${plant.id}" @click=${() => this._go(plant.id)}>
      ${pot(this._picture(plant), due)}
      <span class="x"><b>${plant.name}</b><small class=${due || plant.state === 'check' ? 'thirsty' : ''}>${this._status(plant)}</small>
        ${plant.moisture === null ? nothing : html`<span class="level"><i class=${due ? 'low' : ''} style="width:${plant.moisture}%"></i></span>`}</span>
    </button>`;
  }

  _viewPlant(plant) {
    const { t } = this;
    const due = plant.state === 'thirsty';
    const learning = plant.sensor && !plant.calibrated;
    const wanted = learning && !plant.calibrating_since;
    const ready = plant.calibrating_since && new Date((plant.calibrating_since + CALIBRATE_FOR) * 1000);
    const note = (name, color, title, text) => html`<div class="note">${disc(name, color)}<span class="x"><b>${title}</b><small>${text}</small></span></div>`;
    const warned = [...this._soakedLines(plant), ...warnings([plant]).map((warning) => this._warnLine(warning))];
    const own = this._data.reminders.filter((reminder) => reminder.plant === plant.id);
    return html`<div class="app">
      <div class="head"><button class="round" aria-label=${t.allPlants} @click=${() => this._go(null)}>${icon('back')}</button><div><h1>${plant.name}</h1></div>${this.admin ? this._dots(plant) : nothing}</div>
      <div class="hero" style=${this._tile(plant)}>${pot(this._picture(plant), due)}<div>
        <span class="number">${plant.moisture === null ? html`<small>${plant.sensor ? this._status(plant) : t.noSensorShort}</small>` : html`${plant.moisture}<small> ${t.moist}</small>`}</span>
        ${plant.moisture === null && plant.sensor ? nothing : html`<p class=${due ? 'thirsty' : ''}>${due ? t.stateWaterNow : this._status(plant)}</p>`}
        <small>${this._roomName(plant.area_id)}</small>
        ${plant.last_watered && !learning ? html`<small>${t.lastWatered(this._when(new Date(plant.last_watered)))}</small>` : nothing}
      </div></div>
      ${plant.calibrating_since ? nothing : html`<button class="pill wide ${due || wanted ? 'main' : ''}" ?disabled=${this._busy} @click=${() => this._water(plant)}>${icon('drop')}${wanted ? t.readyWatered : t.watered}</button>`}
      ${plant.trouble ? note('sensor', 'warn', t.stateCheck, t.trouble[plant.trouble]) : nothing}
      ${learning ? note('sensor', 'blue', plant.calibrating_since ? t.stateLearning : t.firstTitle, plant.calibrating_since ? (ready > new Date() ? t.calibratingText(this._when(ready)) : t.calibratingWait) : plant.calibration_failed ? t.calibrateFailed : t.firstText) : nothing}
      ${plant.species ? nothing : plant.own?.book ? note('book', 'warn', t.bookFrom, t.bookNote) : note('info', 'warn', t.ownTitle, t.ownSub)}
      ${plant.noticed?.enough ? html`<div style="margin-top:12px">${this._list(this._noticedLine(plant), 'todo')}</div>` : plant.noticed && due ? note('drop', 'blue', t.moreWater(plant.name), t.moreWaterSub(this._clock(plant.noticed.at))) : nothing}
      ${warned.length ? html`<section data-k="warned"><h2>${t.warnings}</h2>${this._list(warned, 'todo')}</section>` : nothing}
      ${this._viewCare(plant)}
      ${own.length || this.admin ? html`<section><h2>${t.reminders}</h2>${this._list([
        ...own.map((reminder) => this._line(`e-${reminder.id}`, disc('bell', 'light'), reminder.text, this._repeats(reminder), reminder.due ? { end: this._done(reminder.text, (e) => this._tick(e, () => this._call('reminder_done', { reminder: reminder.id }))) } : this.admin ? { action: () => this._openReminder(plant, reminder) } : {})),
        ...(this.admin ? [this._line('remind', disc('plus'), t.reminderAdd, t.reminderAddSub, { action: () => this._openReminder(plant) })] : []),
      ])}</section>` : nothing}
      ${this._viewLight(plant)}
      ${plant.sensor ? html`<section><h2>${t.history}</h2><div class="card pad">${this._history?.length ? html`<blattwerk-chart .history=${this._history} .threshold=${plant.threshold} .t=${t} .language=${this.lang} .label=${t.historyLabel(plant.moisture === null ? '–' : this._percent(plant.moisture), plant.threshold)}></blattwerk-chart>` : html`<p class="calm">${plant.calibrated ? t.loading : t.historyEmpty}</p>`}</div></section>` : nothing}
      ${this._viewValues(plant)}
    </div>`;
  }

  _viewCare(plant) {
    const { t } = this;
    const weeks = plant.own?.feed ?? this._species.get(plant.species)?.feed;
    const lines = careGroups([plant]).map(({ kind, task }) => {
      const [title, sub] = t.tasks[kind];
      return this._line(`t-${kind}`, disc(TASK_ICONS[task], 'good'), title, sub(weeks), { end: this._done(title, (e) => this._care(e, task, [plant])) });
    });
    if (!lines.length) lines.push(this._line('quiet', disc('check', 'good'), null, plant.room.resting ? t.careRest : t.careNone));
    if (plant.species) lines.push(this._line('guide', disc('book'), t.guide, t.guideSub, { action: () => { this._sheet = { step: 'guide', back: [], plant: plant.id }; } }));
    return html`<section><h2>${t.careNow}</h2>${this._list(lines)}</section>`;
  }

  _viewLight(plant) {
    const { t } = this;
    const need = this._need(plant);
    const room = this._data.rooms[plant.area_id];
    if (!need) return nothing;
    if (!room || plant.cell === null) return this.admin ? html`<section><h2>${t.light}</h2>${this._list([this._line('place', disc('spot'), t.placeMissing, t.placeMissingSub, { action: () => this._openPlace(plant) })])}</section>` : nothing;
    const grid = this._grid(room.windows, need, plant.area_id);
    const best = grid && !grid.cells[plant.cell].fits && grid.best !== null && grid.cells[grid.best].fits ? grid.best : null;
    const measuring = this._data.measuring?.plant === plant.id;
    return html`<section><h2>${t.light}</h2>
      ${this._verdict(room, plant.cell, grid)}
      ${grid ? html`<div class="card pad" style="margin-top:12px">${room.light ? html`<small>${t.measuredShare(Math.round(room.light.share * 100))}</small>` : nothing}${year({ t, lang: this.lang, months: grid.cells[plant.cell].months, need: grid.need })}</div>` : nothing}
      ${best === null ? nothing : html`<button class="pill wide" ?disabled=${!this.admin} @click=${() => this._openPlace(plant, best)}>${t.better(this._placeName(room.windows, best))}</button>`}
      ${measuring ? html`<div style="margin-top:12px">${this._list(this._measuringLine())}</div>` : this.admin && !room.light && room.windows.length ? html`<button class="note" @click=${() => this._openMeasure(plant)}>${disc('eye', 'light')}<span class="x"><b>${t.measureTip}</b><small>${t.measureTipSub}</small></span>${icon('go')}</button>` : nothing}
    </section>`;
  }

  // What the sensors in the room say, and what the plant likes.
  _viewValues(plant) {
    const { t } = this;
    const { room } = plant;
    const species = this._species.get(plant.species);
    const air = plant.own?.air ?? species?.air;
    const warmth = plant.own ? this._range([plant.own.min, plant.own.max]) : species && this._range(species.soil.slice(1));
    const lines = [];
    const add = (key, name, label, value, ideal) => value !== null && lines.push(this._line(`v-${key}`, disc(name), label, ideal && t.ideal(ideal), { thin: true, end: html`<b>${value}</b>` }));
    const soil = room.soil_temperature === null ? room.soil_guess : room.soil_temperature;
    if (soil !== null) add('soil', 'warmth', species?.water === 'calendar' ? t.rootWarmth : t.soilWarmth, room.soil_temperature === null ? t.about(this._degrees(soil)) : this._degrees(soil), warmth);
    if (room.temperature !== null) add('air', 'room', t.temperature, this._degrees(room.temperature), soil === null ? warmth : null);
    if (room.humidity !== null) add('humidity', 'air', t.airMoisture, this._percent(room.humidity), air && air !== 'dry' ? t.airIdeal[air] : null);
    if (room.light !== null) add('light', 'sun', t.brightness, `${room.light.toLocaleString(this.lang)} lx`);
    const names = [...new Set(Object.values(room.sources).flat().map((id) => this.hass.states[id]?.attributes.friendly_name || id))];
    return html`<section><h2>${t.values}</h2><div class="card">
      ${lines.length ? html`<div class="list">${lines.map((line) => line.row)}</div>` : nothing}
      <div class="pad calm" style=${lines.length ? 'border-top:1px solid var(--line)' : ''}><p>${t.drying(room.demand)}${room.resting ? ` ${t.resting}` : ''}</p>${room.warm_spot ? html`<p>${t.spotWarm[plant.spot]}</p>` : nothing}<small>${names.length ? t.climateFrom(names.join(', ')) : plant.area_id ? t.climateNone : t.climateNoRoom}</small></div>
    </div></section>`;
  }

  // "Süden, Westen", every direction once.
  _facings(windows) {
    return [...new Set(joined(windows).map(({ faces }) => this.t.directions[faces / 45]))].join(', ');
  }

  _roomText(room) {
    const { t } = this;
    return `${t.windowsOf(this._facings(room.windows))}. ${t.heating}: ${t.heatings[room.heating]}`;
  }

  // The rows of the menu for one plant. Deleting stands apart from the rest.
  _settingsOf(plant) {
    const { t } = this;
    const room = this._data.rooms[plant.area_id];
    const species = this._species.get(plant.species);
    const measured = this._data.measuring?.plant === plant.id;
    const row = (key, name, title, sub, open, color) => this._line(`s-${key}`, disc(name, color), title, sub, { action: () => this._fromMenu(open) });
    const place = room && plant.cell !== null ? `${this._placeName(room.windows, plant.cell)}, ${t.spots[plant.spot] ?? ''}`.replace(/, $/, '') : t.placeMissing;
    const rows = [
      ...(room?.windows.length && plant.cell !== null && !measured ? [row('measure', 'sun', t.rowMeasure, t.rowMeasureSub, () => this._openMeasure(plant))] : []),
      row('place', 'spot', t.rowPlace, place, () => this._openPlace(plant)),
      ...(room ? [row('room', 'room', t.rowRoom(this._roomName(plant.area_id)), this._roomText(room), () => this._openRoom(plant.area_id))] : []),
      ...(plant.watering === 'calendar' ? [] : [row('sensor', 'sensor', t.rowSensor, plant.sensor ? this.hass.states[plant.sensor]?.attributes.friendly_name || plant.sensor : t.rowSensorNone, () => this._openSensors(plant))]),
      row('limit', 'limit', t.rowLimit, plant.sensor ? t.rowLimitSensor(this._percent(plant.threshold)) : daysHere(plant) === plant.interval ? t.every(plant.interval) : t.everyHere(plant.interval, daysHere(plant)), () => this._openLimit(plant)),
      ...(plant.calibrated ? [row('again', 'redo', t.rowRecalibrate, t.rowRecalibrateSub, () => this._ask({ plant: plant.id, title: t.rowRecalibrate, text: t.recalibrateText, label: t.rowRecalibrate, action: () => this._call('recalibrate', { plant: plant.id }) }))] : []),
      ...(plant.own ? [row('values', 'leaf', t.rowValues, t.rowValuesSub, () => this._openOwn(plant))] : []),
      row('name', 'pen', t.rowName, species ? `${species[this.lang]}, ${species.bot}` : t.own, () => { this._sheet = { step: 'name', back: [], plant: plant.id, name: plant.name }; }),
    ];
    return {
      rows,
      danger: row('remove', 'bin', t.rowRemove, t.rowRemoveSub, () => this._ask({ plant: plant.id, title: t.removeTitle(plant.name), text: t.removeText, label: t.delete, danger: true, action: async () => {
        await this._call('delete', { plant: plant.id });
        this._go(null, true);
      } }), 'red'),
    };
  }
}

if (!customElements.get('blattwerk-panel')) customElements.define('blattwerk-panel', BlattwerkPanel);
