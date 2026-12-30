import { LitElement, html, nothing } from 'lit';
import './chart.js';
import { icon } from './icons.js';
import { byRoom, count, daysHere, daysUntil, degrees, searchSpecies, spotsFor, uniqueName } from './model.js';
import { isGerman, strings } from './strings.js';
import { styles } from './styles.js';

const CALIBRATE_FOR = 6 * 3600;

class BlattwerkPanel extends LitElement {
  static styles = styles;
  static properties = {
    hass: { attribute: false },
    narrow: { type: Boolean },
    route: { attribute: false },
    panel: { attribute: false },
    _plants: { state: true },
    _heating: { state: true },
    _catalog: { state: true },
    _failed: { state: true },
    _history: { state: true },
    // The open sheet: { kind, ... } or null.
    _sheet: { state: true },
    _busy: { state: true },
  };

  constructor() {
    super();
    this._sheet = null;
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
    const sensor = this._sheet?.sensor;
    return !before || before.language !== this.hass.language || before.areas !== this.hass.areas || before.user !== this.hass.user || (sensor && before.states[sensor] !== this.hass.states[sensor]);
  }

  willUpdate(changed) {
    if (changed.has('hass') && this.isConnected && !this._unsubscribe) this._subscribe();
    this.t = strings(this.hass?.language);
    this.lang = isGerman(this.hass?.language) ? 'de' : 'en';
    this.admin = Boolean(this.hass?.user?.is_admin);
  }

  updated() {
    const dialog = this.renderRoot.querySelector('dialog');
    if (dialog) {
      if (this._sheet && !dialog.open) dialog.showModal();
      else if (!this._sheet && dialog.open) dialog.close();
    }
    this._loadHistory();
  }

  _subscribe() {
    this._unsubscribe = this.hass.connection.subscribeMessage(
      (data) => {
        this._plants = data.plants;
        this._heating = data.heating;
        this._failed = false;
      },
      { type: 'blattwerk/subscribe' },
    );
    this._unsubscribe.catch(() => {
      this._failed = true;
    });
    this._call('catalog').then(
      (catalog) => {
        this._catalog = catalog;
        this._species = new Map(catalog.species.map((entry) => [entry.id, entry]));
      },
      () => {
        this._failed = true;
      },
    );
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

  get _open() {
    const path = this.route?.path || '';
    return path.startsWith('/plant/') ? this._plants?.find((plant) => plant.id === decodeURIComponent(path.slice(7))) : undefined;
  }

  _go(id, replace = false) {
    // Part of the address, so that the back gesture returns to the list.
    history[replace ? 'replaceState' : 'pushState'](null, '', this.route.prefix + (id ? '/plant/' + encodeURIComponent(id) : ''));
    window.dispatchEvent(new CustomEvent('location-changed', { detail: { replace } }));
    scrollTo(0, 0);
  }

  _close() {
    if (!this._busy) this._sheet = null;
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

  async _update(plant, changes) {
    if (await this._do(() => this._call('update', { plant: plant.id, ...changes }))) this._sheet = null;
  }

  async _water(plant) {
    if (!(await this._do(() => this._call('water', { plant: plant.id })))) return;
    this._toast(!plant.sensor ? this.t.toastWater(daysHere(plant)) : plant.calibrated ? this.t.toastMute : this.t.toastCalibrate);
  }

  _speciesName(id) {
    return this._species?.get(id)?.[this.lang];
  }

  _status(plant) {
    const { t } = this;
    if (plant.state === 'learning') return plant.calibrating_since ? t.calibrating : t.notCalibrated;
    if (plant.state === 'good' && plant.next && !plant.sensor) return t.inDays(Math.max(1, daysUntil(plant.next)));
    return t.state[plant.state];
  }

  // "today at 14:30", in the language of Home Assistant.
  _when(date) {
    const days = daysUntil(`${date.getFullYear()}-${date.getMonth() + 1}-${date.getDate()}`);
    const time = date.toLocaleTimeString(this.hass.language, { hour: '2-digit', minute: '2-digit' });
    if (Math.abs(days) <= 1) return `${new Intl.RelativeTimeFormat(this.hass.language, { numeric: 'auto' }).format(days, 'day')}, ${time}`;
    return date.toLocaleDateString(this.hass.language, { weekday: 'short', day: 'numeric', month: 'long' });
  }

  _calibrating(plant) {
    const ready = new Date((plant.calibrating_since + CALIBRATE_FOR) * 1000);
    return ready > new Date() ? this.t.calibratingText(this._when(ready)) : this.t.calibratingWait;
  }

  _percent(value) {
    return this.lang === 'de' ? `${value} %` : `${value}%`;
  }

  // --- Views

  render() {
    const { t } = this;
    if (!this.hass) return nothing;
    let view;
    if (!this._plants || !this._catalog) view = html`<div class="page"><div class="grow"><p>${this._failed ? t.loadError : t.loading}</p></div></div>`;
    else if (this._open) view = this._viewPlant(this._open);
    else view = this._plants.length ? this._viewList() : this._viewEmpty();
    return html`<div class="glow" aria-hidden="true"><div></div></div>
      ${view}
      <dialog aria-labelledby="sheet-title" @cancel=${(e) => { e.preventDefault(); this._close(); }} @click=${(e) => e.target === e.currentTarget && this._close()}>
        ${this._sheet ? this._viewSheet(this._sheet) : nothing}
      </dialog>`;
  }

  _menu() {
    return this.narrow ? html`<button class="round" aria-label=${this.t.menu} @click=${() => this.dispatchEvent(new CustomEvent('hass-toggle-menu', { bubbles: true, composed: true }))}>${icon('menu')}</button>` : nothing;
  }

  _viewEmpty() {
    const { t } = this;
    return html`<div class="page">
      <div class="head">${this._menu()}<div><h1>Blattwerk</h1></div></div>
      <div class="grow">
        <div class="badge">${icon('leaf', 44)}</div>
        <h2>${t.emptyTitle}</h2>
        <p>${this.admin ? t.emptyText : t.emptyGuest}</p>
        ${this.admin ? html`<button class="act green" @click=${this._startAdd}>${icon('plus')}${t.addFirst}</button>` : nothing}
      </div>
    </div>`;
  }

  _viewList() {
    const { t } = this;
    const plants = this._plants;
    const thirsty = count(plants, 'thirsty');
    const check = count(plants, 'check');
    const water = plants.filter((plant) => plant.state === 'learning' && !plant.calibrating_since).length;
    return html`<div class="page">
      <div class="head">
        ${this._menu()}
        <div><span class="soft">${t.plants(plants.length)}</span><h1>Blattwerk</h1></div>
        ${this.admin ? html`<button class="round" aria-label=${t.add} @click=${this._startAdd}>${icon('plus')}</button>` : nothing}
      </div>
      ${thirsty ? html`<div class="banner orange">${icon('drop')}${t.sumThirsty(thirsty)}</div>` : check || water ? (check === plants.length ? nothing : html`<div class="banner">${icon('drop')}${t.sumNothing}</div>`) : html`<div class="banner green">${icon('drop')}${t.sumGood}</div>`}
      ${check ? html`<div class="banner">${icon('alert')}${t.sumCheck(check)}</div>` : nothing}
      ${water ? html`<div class="banner">${icon('drop')}${t.sumWater(water)}</div>` : nothing}
      ${byRoom(plants, this.hass.areas, t.noRoom, this.lang).map(
        (room) => html`<section><h3>${room.name}</h3>${room.plants.map((plant) => {
          const due = plant.state === 'thirsty';
          return html`<button class="pill ${due ? 'orange' : ''}" @click=${() => this._go(plant.id)}>
            <span class=${due ? 'o' : plant.state === 'check' ? '' : 'g'}>${icon(due ? 'drop' : plant.state === 'check' ? 'alert' : 'leaf')}</span>
            <span class="x"><small>${plant.name}</small><b>${this._status(plant)}</b></span>
            ${plant.moisture === null ? nothing : html`<span class="pct">${this._percent(plant.moisture)}</span>`}
          </button>`;
        })}</section>`,
      )}
      ${this.admin ? html`<section><h3>${t.home}</h3>${this._row('heating', this._heating ? '' : 'o', t.heating, this._heating ? t.heatings[this._heating] : t.choose, () => { this._sheet = { kind: 'heating' }; })}</section>` : nothing}
    </div>`;
  }

  _viewPlant(plant) {
    const { t } = this;
    const due = plant.state === 'thirsty';
    const type = t.watering[plant.watering];
    const area = this.hass.areas[plant.area_id]?.name;
    const learning = plant.sensor && !plant.calibrated;
    const sensor = this.hass.states[plant.sensor];
    return html`<div class="page">
      <div class="head">
        <button class="round" aria-label=${t.back} @click=${() => this._go(null)}>${icon('back')}</button>
        <div><span class="soft">${area || t.noRoom}</span><h1>${plant.name}</h1></div>
      </div>
      <div class="state ${due ? 'orange' : ''}">
        <div class="top"><b>${this._status(plant)}</b>${plant.moisture === null ? nothing : html`<em>${this._percent(plant.moisture)}</em>`}</div>
        ${plant.moisture === null ? nothing : html`<div class="bar" aria-hidden="true"><i style="width:${plant.moisture}%"></i><u style="left:${plant.threshold}%"></u></div>`}
        ${plant.trouble ? html`<p>${t.trouble[plant.trouble]}</p>` : nothing}
        ${learning && plant.calibration_failed ? html`<p>${t.calibrateFailed}</p>` : nothing}
        ${learning ? html`<p>${plant.calibrating_since ? this._calibrating(plant) : t.waterHow}</p>` : html`<p>${this._rule(plant, type)}</p>`}
        ${plant.sensor && plant.state === 'good' && plant.next ? html`<p>${t.forecast(daysUntil(plant.next))}</p>` : nothing}
        ${plant.last_watered && !learning ? html`<p>${t.lastWatered(this._when(new Date(plant.last_watered)))}</p>` : nothing}
      </div>
      ${plant.calibrating_since ? nothing : html`<button class="act wide ${due || learning ? 'blue' : ''}" ?disabled=${this._busy} @click=${() => this._water(plant)}>${icon('drop')}${learning ? t.waterJust : t.water}</button>`}
      ${plant.sensor
        ? html`<div class="card"><h3>${t.history}</h3>${this._history?.length ? html`<blattwerk-chart .history=${this._history} .threshold=${plant.threshold} .t=${t} .language=${this.hass.language} .label=${t.historyLabel(plant.moisture === null ? '–' : this._percent(plant.moisture), plant.threshold)}></blattwerk-chart>` : html`<p class="soft">${plant.calibrated ? t.loading : t.historyEmpty}</p>`}</div>`
        : nothing}
      ${this._viewLikes(plant)}
      <section>
        ${plant.species ? html`<button class="pill" @click=${() => { this._sheet = { kind: 'care', plant }; }}><span class="g">${icon('book')}</span><span class="x"><small>${t.careSub}</small><b>${t.care}</b></span></button>` : nothing}
        ${this._row('leaf', 'g', t.species, plant.species ? this._speciesName(plant.species) || t.own : `${t.own}, ${type}`, () => { this._sheet = { kind: 'species', plant, query: '' }; })}
        ${this._row('spot', plant.room.warm_spot ? 'o' : 'g', t.spot, plant.spot ? t.spots[plant.spot] : t.spotNone, () => { this._sheet = { kind: 'spot', plant }; })}
        ${plant.watering === 'calendar' ? nothing : this._row('sensor', 'a', t.sensor, plant.sensor ? sensor?.attributes.friendly_name || plant.sensor : t.noSensor, () => this._openSensors({ plant, title: plant.name }))}
        ${plant.sensor
          ? this._row('limit', 'a', t.threshold, this._percent(plant.threshold), () => { this._sheet = { kind: 'threshold', plant, value: plant.threshold }; })
          : this._row('calendar', 'b', t.interval, t.days(plant.interval), () => { this._sheet = { kind: 'interval', plant, value: plant.interval }; })}
        ${this.admin
          ? html`${this._row('pen', '', `${t.name}, ${t.room}`, `${plant.name}, ${area || t.noRoom}`, () => { this._sheet = { kind: 'name', plant, name: plant.name, area_id: plant.area_id }; })}
              ${plant.calibrated ? this._row('redo', '', t.recalibrateSub, t.recalibrate, () => { this._sheet = { kind: 'confirm', title: t.recalibrate, text: t.recalibrateText, label: t.recalibrate, action: () => this._confirmed(() => this._call('recalibrate', { plant: plant.id })) }; }) : nothing}
              <button class="plain error" @click=${() => this._askDelete(plant)}>${t.remove}</button>`
          : nothing}
      </section>
    </div>`;
  }

  _rule(plant, type) {
    const { t } = this;
    if (plant.sensor) return t.rule(type, plant.threshold);
    const here = daysHere(plant);
    return here === plant.interval ? t.ruleDays(here) : t.ruleRoom(plant.interval, here);
  }

  _degrees(celsius) {
    return degrees(celsius, this.hass.config?.unit_system?.temperature);
  }

  // "18 bis 24 °C", the unit only once.
  _range([low, high]) {
    return this.t.range(this._degrees(low).split(' ')[0], this._degrees(high));
  }

  // What the plant likes and what the sensors in its room say right now.
  _viewLikes(plant) {
    const { t } = this;
    const { room } = plant;
    const species = this._species.get(plant.species);
    const calendar = plant.watering === 'calendar';
    const warmth = room.soil_temperature ?? room.soil_guess ?? room.temperature;
    const line = (name, color, label, ideal, now) => ideal || now !== null ? html`<li><span class=${color}>${icon(name)}</span><span class="x"><small>${label}</small>${ideal ? html`<b>${ideal}</b>` : nothing}</span>${now === null ? nothing : html`<span class="now"><small>${t.now}</small><b>${now}</b></span>`}</li>` : nothing;
    const percent = (value) => (value === null ? null : this._percent(value));
    const temperature = (value) => (value === null ? null : this._degrees(value));
    const names = Object.values(room.sources).flat().map((id) => this.hass.states[id]?.attributes.friendly_name || id);
    const hints = {
      cold: () => t.hint.cold(this._degrees(warmth), this._degrees(species.soil[0])),
      cool: () => t.hint.cool(this._degrees(warmth), this._degrees(species.soil[1])),
      hot: () => t.hint.hot(this._degrees(warmth), this._degrees(species.soil[2])),
      dry_air: () => t.hint.dry_air(percent(room.humidity), t.airIdeal[species.air]),
      dark: () => t.hint.dark,
    };
    return html`<div class="card">
      <h3>${species ? t.likes : t.climate}</h3>
      ${species ? room.hints.map((hint) => html`<p class="hint"><span class="o">${icon('alert')}</span>${hints[hint]()}</p>`) : nothing}
      <ul>
        ${calendar ? nothing : line('drop', 'b', t.soilMoisture, t.soilMoistureIdeal(this._lowest(plant)), percent(plant.moisture))}
        ${species ? line('warmth', 'o', calendar ? t.rootWarmth : t.soilWarmth, this._range(species.soil.slice(1)), room.soil_guess === null ? temperature(room.soil_temperature) : t.about(temperature(room.soil_guess))) : nothing}
        ${line('room', 'g', t.temperature, null, temperature(room.temperature))}
        ${line('air', 'b', t.airMoisture, species && t.airIdeal[species.air], percent(room.humidity))}
        ${line('sun', 'a', t.light, species && t.lightIdeal[species.light], room.light === null ? null : `${room.light} lx`)}
      </ul>
      <p>${t.drying(room.demand)}${room.resting ? ` ${t.resting}` : ''}</p>
      ${room.warm_spot ? html`<p>${t.spotWarm[plant.spot]}</p>` : nothing}
      <p class="soft">${names.length ? t.climateFrom([...new Set(names)].join(', ')) : plant.area_id ? t.climateNone : t.climateNoRoom}</p>
    </div>`;
  }

  // Below this moisture it is time for water.
  _lowest(plant) {
    return plant.threshold ?? this._catalog.watering[plant.watering].threshold;
  }

  // One setting: a button for admins, plain information for everybody else.
  _row(name, color, label, value, action) {
    const inside = html`<span class=${color}>${icon(name)}</span><span class="x"><small>${label}</small><b>${value}</b></span>`;
    return this.admin ? html`<button class="pill" @click=${action}>${inside}</button>` : html`<div class="pill">${inside}</div>`;
  }

  async _confirmed(action) {
    if (await this._do(action)) this._sheet = null;
  }

  _askDelete(plant) {
    const { t } = this;
    this._sheet = {
      kind: 'confirm',
      title: t.removeTitle(plant.name),
      text: t.removeText,
      label: t.delete,
      danger: true,
      action: async () => {
        await this._confirmed(() => this._call('delete', { plant: plant.id }));
        if (!this._sheet) this._go(null, true);
      },
    };
  }

  // --- Adding: species, then sensor, then name, room and watering.

  _startAdd() {
    this._sheet = { kind: 'species', query: '' };
  }

  _pickSpecies(species, watering) {
    const { plant } = this._sheet;
    if (plant) {
      const change = () => this._update(plant, species ? { species: species.id } : { species: null, watering });
      if (plant.calibrated && watering === 'calendar') this._askDropSensor(change);
      else change();
      return;
    }
    const add = { species: species?.id ?? null, watering, title: species?.[this.lang] ?? this.t.own };
    if (watering === 'calendar') this._finish(add, null);
    else this._openSensors(add);
  }

  async _openSensors(context) {
    if (this._busy) return;
    this._busy = true;
    try {
      this._sheet = { kind: 'sensors', ...context, sensors: await this._call('sensors') };
    } catch (error) {
      this._toast(this._error(error));
    } finally {
      this._busy = false;
    }
  }

  _pickSensor(sensor) {
    const { plant, ...context } = this._sheet;
    const { t } = this;
    if (!plant) this._finish(context, sensor);
    else if ((sensor?.entity_id ?? null) === plant.sensor) this._sheet = null;
    else {
      const change = () => this._update(plant, { sensor: sensor?.entity_id ?? null });
      if (plant.calibrated && !sensor) this._askDropSensor(change);
      else if (plant.calibrated) this._sheet = { kind: 'confirm', title: t.changeSensorTitle, text: t.changeSensorText, label: t.changeSensor, action: change };
      else change();
    }
  }

  _askDropSensor(action) {
    const { t } = this;
    this._sheet = { kind: 'confirm', title: t.dropSensorTitle, text: t.dropSensorText, label: t.dropSensor, action };
  }

  _finish({ species, watering, title }, sensor) {
    this._sheet = { kind: 'finish', species, watering, sensor: sensor?.entity_id ?? null, name: species ? uniqueName(title, this._plants) : '', area_id: sensor?.area_id ?? null, spot: null };
  }

  async _add(sheet, watered) {
    const { species, watering, sensor, name, area_id, spot } = sheet;
    let id;
    const done = await this._do(async () => {
      ({ id } = await this._call('add', { name, species, watering, sensor, area_id, spot, watered }));
    });
    if (!done) return;
    this._sheet = null;
    this._go(id);
  }

  // --- Sheets

  _viewSheet(sheet) {
    const { t } = this;
    const views = { species: this._sheetSpecies, watering: this._sheetWatering, sensors: this._sheetSensors, finish: this._sheetFinish, threshold: this._sheetThreshold, interval: this._sheetInterval, name: this._sheetName, spot: this._sheetSpot, heating: this._sheetHeating, care: this._sheetCare, confirm: this._sheetConfirm };
    const [title, body] = views[sheet.kind].call(this, sheet);
    return html`<div class="sheet">
      <header><h2 id="sheet-title">${title}</h2><button class="round" aria-label=${t.close} @click=${this._close}>${icon('close')}</button></header>
      ${sheet.error ? html`<p class="error" role="alert">${sheet.error}</p>` : nothing}
      ${body}
    </div>`;
  }

  _set(values) {
    this._sheet = { ...this._sheet, ...values, error: undefined };
  }

  _sheetSpecies(sheet) {
    const { t } = this;
    const hits = searchSpecies(this._catalog.species, sheet.query, this.lang);
    return [
      t.pickSpecies,
      html`<div class="stick"><input type="search" autofocus placeholder=${t.search} aria-label=${t.search} .value=${sheet.query} @input=${(e) => this._set({ query: e.target.value })} /></div>
        <div class="list tall">
          ${hits.length ? nothing : html`<p class="soft" role="status">${t.noHits}</p>`}
          ${hits.map((entry) => html`<button class="pill" ?disabled=${this._busy} @click=${() => this._pickSpecies(entry, entry.water)}><span class="g">${icon('leaf')}</span><span class="x"><small>${entry.bot}</small><b>${entry[this.lang]}</b></span></button>`)}
          <button class="pill" @click=${() => { this._sheet = { kind: 'watering', plant: sheet.plant }; }}>${icon('plus')}<span class="x"><small>${t.notListedSub}</small><b>${t.notListed}</b></span></button>
        </div>`,
    ];
  }

  _sheetWatering() {
    const { t } = this;
    return [
      t.pickWatering,
      html`<div class="list">
        ${Object.keys(t.watering).map((type) => html`<button class="pill" ?disabled=${this._busy} @click=${() => this._pickSpecies(null, type)}><span class=${type === 'calendar' ? 'b' : 'g'}>${icon(type === 'calendar' ? 'calendar' : 'drop')}</span><span class="x"><small>${t.wateringHint[type]}</small><b>${t.watering[type]}</b></span></button>`)}
      </div>`,
    ];
  }

  _sheetSensors(sheet) {
    const { t } = this;
    const own = sheet.plant?.id;
    const free = (sensor) => !sensor.used_by || sensor.used_by === own;
    const sensors = [...sheet.sensors].sort((a, b) => free(b) - free(a));
    const sub = (sensor) => {
      if (own && sensor.used_by === own) return t.sensorHere;
      if (!free(sensor)) return t.sensorUsed(this._plants.find((plant) => plant.id === sensor.used_by)?.name ?? '?');
      return sensor.value === null ? t.sensorSilent : t.sensorFree(Math.round(sensor.value));
    };
    return [
      sheet.title,
      html`<h3>${t.pickSensor}</h3>
        ${sensors.length ? nothing : html`<p class="soft">${t.noSensors}</p>`}
        <div class="list">
          ${sensors.map((sensor) => html`<button class="pill ${own && sensor.used_by === own ? 'green' : ''}" ?disabled=${!free(sensor) || this._busy} @click=${() => this._pickSensor(sensor)}><span class="a">${icon('sensor')}</span><span class="x"><small>${sub(sensor)}</small><b>${sensor.name}</b></span></button>`)}
          <button class="pill" ?disabled=${this._busy} @click=${() => this._pickSensor(null)}><span class="b">${icon('calendar')}</span><span class="x"><b>${t.noSensor}</b></span></button>
        </div>`,
    ];
  }

  _nameAndRoom(sheet) {
    const { t } = this;
    const areas = Object.values(this.hass.areas).sort((a, b) => a.name.localeCompare(b.name, this.lang));
    return html`<label>${t.name}<input maxlength="80" autocomplete="off" .value=${sheet.name} @input=${(e) => this._set({ name: e.target.value })} /></label>
      <label>${t.room}<select @change=${(e) => this._set({ area_id: e.target.value || null })}>
        <option value="" ?selected=${!sheet.area_id}>${t.noRoom}</option>
        ${areas.map((area) => html`<option value=${area.area_id} ?selected=${sheet.area_id === area.area_id}>${area.name}</option>`)}
      </select></label>`;
  }

  _sheetFinish(sheet) {
    const { t } = this;
    const value = Number.parseFloat(this.hass.states[sheet.sensor]?.state);
    const blocked = this._busy || !sheet.name.trim();
    return [
      t.finish,
      html`${this._nameAndRoom(sheet)}
        <label>${t.spot}<select @change=${(e) => this._set({ spot: e.target.value || null })}>
          <option value="" ?selected=${!sheet.spot}>${t.spotNone}</option>
          ${spotsFor(this._heating).map((spot) => html`<option value=${spot} ?selected=${sheet.spot === spot}>${t.spots[spot]}</option>`)}
        </select></label>
        <div class="state">
          <div class="top"><b>${sheet.sensor ? t.notCalibrated : t.ruleDays(this._catalog.watering[sheet.watering].interval)}</b></div>
          <p>${sheet.sensor ? t.waterHow : t.waterCalendar}</p>
          ${Number.isFinite(value) ? html`<p class="top"><span>${t.reading}</span><b>${this._percent(Math.round(value))}</b></p>` : nothing}
        </div>
        <button class="act blue wide" ?disabled=${blocked} @click=${() => this._add(sheet, true)}>${icon('drop')}${t.waterJust}</button>
        <button class="act wide" ?disabled=${blocked} @click=${() => this._add(sheet, false)}>${sheet.sensor ? t.waterLater : t.waterStill}</button>`,
    ];
  }

  _sheetSpot({ plant }) {
    const { t } = this;
    return [
      t.spotTitle,
      html`<div class="list">
          ${spotsFor(this._heating, plant.spot).map((spot) => html`<button class="pill ${plant.spot === spot ? 'green' : ''}" aria-pressed=${plant.spot === spot} ?disabled=${this._busy} @click=${() => this._update(plant, { spot })}><span class=${plant.spot === spot ? '' : 'g'}>${icon('spot')}</span><span class="x"><small>${t.spotHint[spot]}</small><b>${t.spots[spot]}</b></span></button>`)}
        </div>
        ${this._heating ? nothing : html`<button class="act wide" @click=${() => { this._sheet = { kind: 'heating' }; }}>${icon('heating')}${t.heatingTitle}</button>`}`,
    ];
  }

  _sheetHeating() {
    const { t } = this;
    return [
      t.heatingTitle,
      html`<p class="soft">${t.heatingText}</p>
        <div class="list">
          ${Object.entries(t.heatings).map(([heating, name]) => html`<button class="pill ${this._heating === heating ? 'green' : ''}" aria-pressed=${this._heating === heating} ?disabled=${this._busy} @click=${() => this._confirmed(() => this._call('heating', { heating }))}><span class=${this._heating === heating ? '' : 'o'}>${icon('heating')}</span><span class="x"><b>${name}</b></span></button>`)}
        </div>`,
    ];
  }

  _sheetCare({ plant }) {
    const { t } = this;
    const species = this._species.get(plant.species);
    const calendar = species.water === 'calendar';
    const end = species.mix === 'bog' ? t.guideWaterBog : calendar ? t.guideWaterTank : t.guideWaterEnd;
    const part = (name, color, title, ...text) => html`<section class="part"><h3><span class=${color}>${icon(name)}</span>${title}</h3>${text.filter(Boolean).map((line) => html`<p>${line}</p>`)}</section>`;
    return [
      t.careOf(species[this.lang]),
      html`<p class="soft">${species.bot}</p>
        ${part('leaf', 'g', t.guideTip, species['tip_' + this.lang])}
        ${part('drop', 'b', t.guideWater, t.guideWaterText[species.water], calendar ? null : t.guideMoisture(this._catalog.watering[species.water].threshold), end)}
        ${part('sun', 'a', t.guideLight, t.guideLightText[species.light])}
        ${part('warmth', 'o', t.guideWarmth, t.guideWarmthText(this._range(species.soil.slice(1)), this._degrees(species.soil[0])), species.soil[0] > 0 ? t.guideWarmthCold : null, species.rest ? t.guideRest(this._range(species.rest)) : null)}
        ${part('air', 'b', t.guideAir, t.guideAirText[species.air])}
        ${part('plus', 'g', t.guideFeed, species.feed ? t.guideFeedText(species.feed) : t.guideFeedNever)}
        ${part('redo', '', t.guideSoil, t.guideMix[species.mix])}
        ${part('alert', species.pets === 'safe' ? 'g' : 'o', t.guidePets, t.pet[species.pets ?? 'unknown'])}`,
    ];
  }

  _sheetThreshold(sheet) {
    const { t } = this;
    const standard = this._catalog.watering[sheet.plant.watering].threshold;
    return [
      t.threshold,
      html`<p class="soft">${t.thresholdText}</p>
        <div class="value">${this._percent(sheet.value)}</div>
        <input type="range" min="5" max="90" step="5" aria-label=${t.threshold} .value=${String(sheet.value)} @input=${(e) => this._set({ value: Number(e.target.value) })} />
        <button class="plain" @click=${() => this._set({ value: standard })}>${t.standard(this._percent(standard))}</button>
        ${this._save(() => this._update(sheet.plant, { threshold: sheet.value === standard ? null : sheet.value }))}`,
    ];
  }

  _sheetInterval(sheet) {
    const { t } = this;
    const standard = this._catalog.watering[sheet.plant.watering].interval;
    return [
      t.interval,
      html`<p class="soft">${t.intervalText}</p>
        <div class="stepper">
          <button class="round" aria-label=${t.fewer} ?disabled=${sheet.value <= 1} @click=${() => this._set({ value: sheet.value - 1 })}>${icon('minus')}</button>
          <div class="value" aria-live="polite">${t.days(sheet.value)}</div>
          <button class="round" aria-label=${t.more} ?disabled=${sheet.value >= 60} @click=${() => this._set({ value: sheet.value + 1 })}>${icon('plus')}</button>
        </div>
        <button class="plain" @click=${() => this._set({ value: standard })}>${t.standard(t.days(standard))}</button>
        ${this._save(() => this._update(sheet.plant, { interval: sheet.value === standard ? null : sheet.value }))}`,
    ];
  }

  _sheetName(sheet) {
    const changes = {};
    if (sheet.name.trim() !== sheet.plant.name) changes.name = sheet.name;
    if (sheet.area_id !== sheet.plant.area_id) changes.area_id = sheet.area_id;
    return [`${this.t.name}, ${this.t.room}`, html`${this._nameAndRoom(sheet)}${this._save(() => this._update(sheet.plant, changes), !sheet.name.trim())}`];
  }

  _save(action, blocked = false) {
    return html`<button class="act green wide" ?disabled=${blocked || this._busy} @click=${action}>${this.t.save}</button>`;
  }

  _sheetConfirm(sheet) {
    return [
      sheet.title,
      html`<p class="soft">${sheet.text}</p>
        <button class="act wide ${sheet.danger ? 'red' : 'blue'}" ?disabled=${this._busy} @click=${sheet.action}>${sheet.label}</button>
        <button class="act wide" @click=${this._close}>${this.t.cancel}</button>`,
    ];
  }
}

if (!customElements.get('blattwerk-panel')) customElements.define('blattwerk-panel', BlattwerkPanel);
