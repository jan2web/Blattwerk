import { html, nothing } from 'lit';
import { keyed } from 'lit/directives/keyed.js';
import { repeat } from 'lit/directives/repeat.js';
import { askForCompass, hasCompass, needsHttps } from './compass.js';
import { disc, icon } from './icons.js';
import { dayAfter, daysUntil, emptyLayout, guessed, joined, layoutOf, outdoorSensor, searchSpecies, spotOf, standOf, standsAt, toggleSpot, turnWindow, uniqueName, windowsOf } from './model.js';
import { USUAL } from './looks.js';
import { smaller } from './photo.js';
import { measuringPicture, pictureOf, pictures, pot, thumb } from './pictures.js';
import { drawing, plan, pointing } from './plan.js';

// How far along a step is, in percent.
const WAY = { tell: 12, sp: 24, reading: 25, nothing: 25, hit: 27, which: 27, key: 26, found: 28, own: 30, needs: 36, sensor: 42, room: 52, door: 56, windows: 61, facing: 68, compass: 68, heat: 78, place: 88, ready: 100, with: 20, pause: 45, lay: 75 };
const HEAT_ICONS = { radiators: 'heating', floor: 'floor', both: 'heating', other: 'oven' };
const NEEDS = [['sun', 'sun'], ['bright', 'window'], ['half', 'cloud'], ['shade', 'leaf']];
const MIDDLE = 27;

/** Everything that opens from below. Each step is a method that returns { title, body, once }. */
export const Sheets = (Base) =>
  class extends Base {
    _set(values) {
      this._sheet = { ...this._sheet, ...values, error: undefined };
    }

    _next(step, values = {}) {
      const { back, step: from } = this._sheet;
      this._sheet = { ...this._sheet, ...values, error: undefined, back: [...back, from], step };
    }

    _stepBack() {
      const back = [...this._sheet.back];
      this._backwards = true;
      this._sheet = { ...this._sheet, error: undefined, step: back.pop(), back };
    }

    async _finish(action, message) {
      if (!(await this._do(action))) return;
      await this._shut();
      if (message) this._toast(message);
    }

    _ask(question) {
      // From inside another sheet it is one more step, so that one can go back.
      if (this._sheet) this._next('ask', { question });
      else this._sheet = { step: 'ask', back: [], plant: question.plant, question };
    }

    _viewSheet(sheet) {
      const { t } = this;
      const { title, body, once } = this['_step_' + sheet.step](sheet);
      const way = !sheet.plant || ['with', 'pause', 'lay'].includes(sheet.step) ? WAY[sheet.step] : undefined;
      return html`<div class="sheet">
        <header>
          <div class="bar">
            ${sheet.back.length ? html`<button class="round" aria-label=${t.goBack} @click=${this._stepBack}>${icon('back')}</button>` : nothing}
            ${way && !sheet.single ? html`<span class="way" aria-hidden="true"><i style="width:${way}%"></i></span>` : html`<span></span>`}
            <button class="round" aria-label=${t.close} @click=${() => this._shut()}>${icon('close')}</button>
          </div>
          ${keyed(sheet.step, html`<div class="title">${once ? html`<span class="once">${once}</span>` : nothing}<h2 id="sheet-title" tabindex="-1">${title}</h2></div>`)}
        </header>
        ${keyed(sheet.step, html`<div class="inside">${sheet.error ? html`<p class="error" role="alert">${sheet.error}</p>` : nothing}${body}</div>`)}
      </div>`;
    }

    // --- Parts

    _choice(picture, title, sub, action, { on, hint, disabled = false } = {}) {
      return html`<button aria-pressed=${on === undefined ? nothing : String(on)} ?disabled=${disabled || this._busy} @click=${action}>${picture}<span class="x">${hint ? html`<em>${hint}</em>` : nothing}<b>${title}</b>${sub ? html`<small>${sub}</small>` : nothing}</span></button>`;
    }

    _main(label, action, disabled = false, name) {
      return html`<button class="pill main wide" ?disabled=${disabled || this._busy} @click=${action}>${name ? icon(name) : nothing}${label}</button>`;
    }

    _second(label, action, disabled = false) {
      return html`<button class="pill wide" ?disabled=${disabled || this._busy} @click=${action}>${label}</button>`;
    }

    _segments(options, chosen, pick, tight = false) {
      const at = options.findIndex(([key]) => key === chosen);
      return html`<div class="seg ${tight ? 'tight' : ''}" style="--n:${options.length};--i:${Math.max(0, at)}">${options.map(([key, label]) => html`<button aria-pressed=${String(key === chosen)} @click=${() => pick(key)}>${label}</button>`)}</div>`;
    }

    _counter(label, value, [low, high], shown, change) {
      const { t } = this;
      return html`<div class="count"><span class="x">${label}</span><span class="counter">
        <button class="round" aria-label="${label}: ${t.fewer}" ?disabled=${value <= low} @click=${() => change(value - 1)}>${icon('minus')}</button>
        <span aria-live="polite">${shown}</span>
        <button class="round" aria-label="${label}: ${t.more}" ?disabled=${value >= high} @click=${() => change(value + 1)}>${icon('plus')}</button></span></div>`;
    }

    // --- The menu behind the three dots, only for administrators

    _openMenu(plant) {
      this._sheet = { step: 'menu', back: [], plant: plant?.id };
    }

    // What opens from the menu leads back to it.
    async _fromMenu(open) {
      const menu = this._sheet;
      await open();
      if (this._sheet && this._sheet !== menu && !this._sheet.back.length) this._sheet = { ...this._sheet, back: [menu.step] };
    }

    _step_menu({ plant: id }) {
      const { t } = this;
      const plant = id && this._plantOf(id);
      const { rows, danger } = plant ? this._settingsOf(plant) : this._settings();
      return {
        title: plant ? t.settingsOf(plant.name) : t.settings,
        body: html`${this._list(rows)}${danger ? this._list([danger], 'last') : nothing}<small class="foot">${t.settingsAdmin}</small>`,
      };
    }

    _step_look() {
      const { t } = this;
      const { look } = this._data;
      const pick = (next) => this._do(() => this._call('look', { look: next }));
      const auto = this._nordlicht ? t.lookLike(t.looks[this._nordlicht]) : t.lookNone(t.looks[USUAL]);
      return {
        title: t.look,
        body: html`<div class="pick">${[[null, t.lookAuto, auto], ...Object.entries(t.looks).map(([key, name]) => [key, name, t.lookSub[key]])].map(([key, name, sub]) => this._choice(disc(look === key ? 'check' : key ? 'circle' : 'look'), name, sub, () => pick(key), { on: look === key }))}</div>`,
      };
    }

    // --- Messages

    async _openTell(setup = false) {
      await this._do(async () => {
        const phones = await this._call('phones');
        const { house } = this._data;
        const mine = phones.filter((phone) => phone.user_id === this.hass.user.id && phone.reachable).map((phone) => phone.id);
        this._sheet = { step: 'tell', back: [], setup, single: !setup, phones, chosen: house?.phones.length ? house.phones : mine, time: house?.time ?? '18:00' };
      });
    }

    _step_tell({ phones, chosen, time, setup }) {
      const { t } = this;
      const save = async (house) => {
        if (setup) {
          if (await this._do(() => this._call('house', house))) this._next('sp', { query: '' });
        } else await this._finish(() => this._call('house', house), t.saved);
      };
      const known = chosen.filter((id) => phones.some((phone) => phone.id === id));
      return {
        title: t.tellTitle,
        once: t.onceHouse,
        body: html`<p>${t.tellText}</p>
          <label class="field"><b>${t.tellTime}</b><input class="big-time" type="time" required .value=${time} @input=${(e) => this._set({ time: e.target.value })} /></label>
          ${phones.length
            ? html`<div class="field"><b>${t.tellPhones}</b><div class="card list">${phones.map((phone) => html`<button role="switch" aria-checked=${String(known.includes(phone.id))} @click=${() => this._set({ chosen: known.includes(phone.id) ? known.filter((id) => id !== phone.id) : [...known, phone.id] })}>${disc('phone')}<span class="x"><b>${phone.name}</b>${phone.reachable ? nothing : html`<small>${t.tellBlocked}</small>`}</span><span class="switch"></span></button>`)}</div></div>
              ${this._main(setup ? t.next : t.save, () => save({ time, phones: known }), !time || !known.length)}
              ${this._second(t.tellTest, () => this._do(async () => {
                const { sent } = await this._call('test_message', { phones: known });
                if (sent) this._toast(t.tellTested(sent));
                if (!sent) this._sheet = { ...this._sheet, error: t.tellTestFailed };
              }), !known.length)}`
            : html`<div class="note">${disc('phone', 'warn')}<span class="x"><small>${t.tellNoPhones}</small></span></div>`}
          ${this._second(t.tellNo, () => save({ time: null, phones: [] }))}`,
      };
    }

    // --- Adding a plant

    _startAdd() {
      this._sheet = { step: 'sp', back: [], query: '' };
    }

    // Goes on with a plant of the catalogue, or makes it the new species of a plant.
    _pick(species) {
      if (this._sheet.plant) return this._changeSpecies(species);
      const next = { species: species.id, own: null, watering: species.water, sensor: null };
      return species.water === 'calendar' ? this._next('room', next) : this._loadSensors(next);
    }

    _ownPlant(name) {
      const { own } = this._sheet;
      const { interval } = this._catalog.watering.dry_well;
      this._next('own', { species: null, own: (!own?.book && own) || { picture: 'leaves', light: 'half', feed: 4, min: 12, max: 30 }, watering: 'dry_well', interval, name });
    }

    _askBook(text) {
      if (this._data.book) this._searchBook(text);
      else this._next('key', { query: text, id: '', secret: '' });
    }

    _step_sp({ query = '', plant }) {
      const { t } = this;
      const { by, name } = this._data.photo;
      const hits = searchSpecies(this._catalog.species, query, this.lang);
      const wanted = query.trim();
      const take = html`${disc('camera')}<span class="x"><b>${t.photoTake}</b><small>${t.photoTakeSub}</small></span>`;
      return {
        title: t.pickPlant,
        body: html`${by === 'off' ? nothing : html`
            ${by ? html`<label class="take">${take}${this._camera()}</label><p class="who">${t.photoTo(by === 'ai' ? name : t.photoPlantnet)}<button @click=${this._openCamera}>${t.photoChange}</button></p>` : html`<button class="take" ?disabled=${this._busy} @click=${this._openCamera}>${take}</button>`}
            <div class="or">${t.photoOr}</div>`}
          <div class="stick"><input type="search" placeholder=${t.search} aria-label=${t.search} autocomplete="off" .value=${query} @input=${(e) => this._set({ query: e.target.value })} /></div>
          <div class="pick tall">
            ${hits.length ? nothing : html`<p class="calm" role="status">${t.noHits}</p>`}
            ${plant || wanted ? nothing : this._choice(disc('plus'), t.ownAdd, t.ownAddSub, () => this._ownPlant(''))}
            ${repeat(hits, (entry) => entry.id, (entry) => this._choice(thumb(pictureOf(entry.id)), entry[this.lang], entry.bot, () => this._pick(entry)))}
            ${!plant && wanted.length > 2 ? this._choice(disc('book', 'good'), t.bookSearch, t.bookSearchSub, () => this._askBook(wanted)) : nothing}
            ${plant || !wanted ? nothing : this._choice(disc('plus'), t.ownAddNamed(wanted), t.ownAddSub, () => this._ownPlant(wanted))}
          </div>`,
      };
    }

    // --- Recognising a plant in a photo

    _camera() {
      return html`<input type="file" accept="image/*" capture="environment" @change=${this._look} />`;
    }

    _cameraPill(label, main = false) {
      return html`<label class="pill wide ${main ? 'main' : ''}">${icon('camera')}${label}${this._camera()}</label>`;
    }

    async _look({ target }) {
      const [file] = target.files;
      if (!file) return;
      const from = this._sheet;
      // A second photo takes the place of the first one: both lead back to the search.
      const search = { ...from, step: 'sp', back: from.step === 'sp' ? from.back : from.back.slice(0, -1) };
      let reading;
      try {
        const photo = await smaller(file).catch(() => Promise.reject({ code: 'photo_bad' }));
        if (this._sheet !== from) return;
        reading = { ...from, photo, hits: undefined, error: undefined, step: 'reading', back: [...search.back, 'sp'] };
        this._sheet = reading;
        const { found: hits, sure } = await this._call('photo_look', { photo: photo.split(',')[1] });
        // Somebody went back or closed the sheet in the meantime.
        if (this._sheet !== reading) return;
        this._sheet = { ...reading, hits, step: !hits.length ? 'nothing' : sure ? 'hit' : 'which' };
      } catch (error) {
        if (this._sheet === (reading ?? from)) this._sheet = { ...search, error: this._error(error) };
      } finally {
        // Without this some phones do not notice a second photo.
        target.value = '';
      }
    }

    _shot(photo, reading = false) {
      return html`<div class="shot"><img src=${photo} alt="" />${reading ? html`<i></i>` : nothing}</div>`;
    }

    _step_reading({ photo }) {
      const { t } = this;
      return { title: t.photoReading, body: html`${this._shot(photo, true)}<p role="status">${t.photoReadingSub}</p>` };
    }

    _nameOf({ id, bot, name }) {
      return this._species.get(id)?.[this.lang] ?? (name || bot);
    }

    // One of the plants that it could be. Those without an ID are not in the catalogue.
    _hit(hit) {
      const { t } = this;
      const { plant } = this._sheet;
      const action = () => (hit.id ? this._pick(this._species.get(hit.id)) : this._ownPlant(this._nameOf(hit)));
      return this._choice(hit.id ? thumb(pictureOf(hit.id)) : disc('leaf'), this._nameOf(hit), hit.id ? hit.bot : t.photoNew, action, { disabled: Boolean(!hit.id && plant) });
    }

    _step_hit({ photo, hits: [first, ...others], plant }) {
      const { t } = this;
      return {
        title: t.photoIs(this._nameOf(first)),
        body: html`<div class="hit">${pot(first.id ? pictureOf(first.id) : 'leaves')}<span class="x"><img class="mine" src=${photo} alt=${t.photoMine} /><span class="sure">${t.photoSure}</span><small>${first.bot}</small></span></div>
          ${first.id
            ? this._main(t.photoYes, () => this._pick(this._species.get(first.id)))
            : html`<p>${plant ? t.photoNewOnly : t.photoNewText}</p>
              ${plant ? nothing : html`${this._main(t.photoNewGo, () => this._ownPlant(this._nameOf(first)))}${this._second(t.bookSearch, () => this._askBook(first.bot))}`}`}
          ${others.length ? html`<div class="or">${t.photoOthers}</div><div class="pick">${others.map((hit) => this._hit(hit))}</div>` : nothing}
          ${this._cameraPill(t.photoAgain)}`,
      };
    }

    _step_which({ photo, hits }) {
      const { t } = this;
      return {
        title: hits.length > 1 ? t.photoWhich : t.photoMaybe(this._nameOf(hits[0])),
        body: html`${this._shot(photo)}<p>${t.photoWhichText}</p>
          <div class="pick">${hits.map((hit) => this._hit(hit))}</div>
          ${this._cameraPill(t.photoClose)}
          ${this._second(t.photoNone(hits.length), () => this._stepBack())}`,
      };
    }

    _step_nothing({ photo }) {
      const { t } = this;
      return {
        title: t.photoNothing,
        body: html`${this._shot(photo)}<p>${t.photoNothingText}</p>${this._cameraPill(t.photoAgain, true)}${this._second(t.photoSearch, () => this._stepBack())}`,
      };
    }

    async _openCamera() {
      await this._do(async () => {
        const ais = await this._call('photo_options');
        const { by, entity } = this._data.photo;
        this._next('camera', { ais, by, entity, key: '' });
      });
    }

    _step_camera({ ais, by, entity, key }) {
      const { t } = this;
      const connected = this._data.photo.by === 'plantnet';
      const save = async () => {
        const same = by === 'plantnet' && connected && !key.trim();
        const choice = { by, ...(by === 'ai' ? { entity } : {}), ...(by === 'plantnet' ? { key: key.trim() } : {}) };
        if (same || (await this._do(() => this._call('photo_choose', choice)))) this._stepBack();
      };
      const row = (name, title, sub, on, values, disabled) => this._choice(disc(name), title, sub, () => this._set(values), { on, disabled });
      return {
        title: t.photoBy,
        once: t.onceHouse,
        body: html`<div class="pick">
            ${ais.length ? ais.map((ai) => row('spark', ai.name, t.photoAi, by === 'ai' && entity === ai.entity, { by: 'ai', entity: ai.entity })) : row('spark', t.photoAi, t.photoNoAi, false, {}, true)}
            ${row('leaf', t.photoPlantnet, t.photoPlantnetSub, by === 'plantnet', { by: 'plantnet' })}
            ${row('close', t.photoOff, t.photoOffSub, by === 'off', { by: 'off' })}
          </div>
          ${by === 'plantnet' ? html`<label class="field"><b>${t.photoKey}</b><input type="password" autocomplete="off" maxlength="200" placeholder=${connected ? t.photoKeySaved : ''} .value=${key} @input=${(e) => this._set({ key: e.target.value })} /></label>
            <p>${t.photoKeyText} <a href="https://my.plantnet.org" target="_blank" rel="noreferrer">my.plantnet.org</a></p>` : nothing}
          ${t.photoNetText[by] ? html`<div class="note">${disc('lock')}<span class="x"><b>${t.photoNet}</b><small>${t.photoNetText[by]} ${t.photoNetAlways}</small></span></div>` : nothing}
          ${this._main(t.save, save, !by || (by === 'plantnet' && !connected && !key.trim()))}`,
      };
    }

    // --- The Open Plantbook

    async _searchBook(text) {
      await this._do(async () => {
        const found = await this._call('book_search', { text });
        this._next('found', { found });
      });
    }

    _step_key({ id, secret, query }) {
      const { t } = this;
      const connect = async () => {
        if (!(await this._do(() => this._call('book_connect', { client_id: id, client_secret: secret })))) return;
        // Going back from the results leads to the search and not here.
        this._stepBack();
        await this._searchBook(query.trim());
      };
      return {
        title: t.bookKey,
        once: t.onceHouse,
        body: html`<p>${t.bookKeyText} <a href="https://open.plantbook.io" target="_blank" rel="noreferrer">open.plantbook.io</a></p>
          <label class="field"><b>Client ID</b><input autocomplete="off" autocapitalize="off" spellcheck="false" maxlength="200" .value=${id} @input=${(e) => this._set({ id: e.target.value })} /></label>
          <label class="field"><b>Client Secret</b><input type="password" autocomplete="off" maxlength="300" .value=${secret} @input=${(e) => this._set({ secret: e.target.value })} /></label>
          ${this._main(t.bookConnect, connect, !id.trim() || !secret.trim())}
          <small>${t.bookKeyHint}</small>`,
      };
    }

    _step_found({ found, query }) {
      const { t } = this;
      const pick = ({ pid }) =>
        this._do(async () => {
          const { name, light, water, air, warmth } = await this._call('book_plant', { pid });
          const watering = water ?? 'dry_well';
          const [min, max] = warmth ?? [12, 30];
          const unknown = [!light && t.light, !water && t.guideWater, !warmth && t.guideWarmth, t.guideFeed].filter(Boolean);
          this._next('needs', { species: null, name, watering, interval: this._catalog.watering[watering].interval, unknown, own: { picture: 'leaves', light: light ?? 'half', feed: 4, min, max, book: pid, ...(air ? { air } : {}) } });
        });
      return {
        title: t.bookFound,
        body: html`${found.length ? nothing : html`<p>${t.bookNothing(query.trim())}</p>`}
          <div class="pick">${found.map((plant) => this._choice(disc('leaf', 'good'), plant.name, plant.bot === plant.name ? '' : plant.bot, () => pick(plant)))}</div>
          ${found.length ? nothing : this._second(t.goBack, () => this._stepBack())}`,
      };
    }

    _step_own({ name = '', own }) {
      const { t } = this;
      return {
        title: t.own,
        body: html`<div class="note">${disc('info', 'warn')}<span class="x"><b>${t.ownNote}</b><small>${t.ownNoteSub}</small></span></div>
          <label class="field"><b>${t.ownName}</b><input maxlength="80" autocomplete="off" placeholder=${t.ownNameExample} .value=${name} @input=${(e) => this._set({ name: e.target.value })} /></label>
          ${this._pictures(own)}
          ${this._main(t.next, () => this._next('needs'), !name.trim())}`,
      };
    }

    _pictures(own) {
      const { t } = this;
      return html`<div class="field"><b>${t.ownPicture}</b><div class="pictures">${pictures.map((key) => html`<button aria-pressed=${String(own.picture === key)} aria-label=${t.pictures[key]} @click=${() => this._set({ own: { ...own, picture: key } })}>${pot(key)}</button>`)}</div></div>`;
    }

    _openOwn(plant) {
      this._sheet = { step: 'needs', back: [], plant: plant.id, name: plant.name, own: { ...plant.own }, watering: plant.watering, interval: plant.interval ?? this._catalog.watering[plant.watering].interval };
    }

    _step_needs({ plant: id, name, own, watering, interval, unknown }) {
      const { t } = this;
      const change = (values) => this._set({ own: { ...own, ...values } });
      const { interval: usual } = this._catalog.watering[watering];
      const save = () => {
        const plant = this._plantOf(id);
        // Only what is new: another way of watering resets the limit of the plant.
        const changes = { own };
        if (watering !== plant.watering) Object.assign(changes, { species: null, watering });
        if (!plant.sensor || watering !== plant.watering) changes.interval = interval === usual ? null : interval;
        return this._finish(() => this._call('update', { plant: id, ...changes }), t.saved);
      };
      return {
        title: t.ownNeeds(name.trim()),
        body: html`${own.book ? html`<div class="note">${disc('book', 'warn')}<span class="x"><b>${t.bookFrom}</b><small>${t.bookNote}${unknown ? ` ${t.bookUnknown(t.andList(unknown))}` : ''}</small></span></div>` : html`<p>${t.ownNeedsText}</p>`}
          ${id || own.book ? this._pictures(own) : nothing}
          <div class="field"><b>${t.light}</b><div class="pick two">${NEEDS.map(([key, name_]) => this._choice(disc(name_), t.needs[key], '', () => change({ light: key }), { on: own.light === key }))}</div></div>
          ${watering === 'calendar' ? nothing : html`<div class="field"><b>${t.waterWhen}</b>${this._segments(Object.entries(t.waterTypes), watering, (type) => this._set({ watering: type, interval: this._catalog.watering[type].interval }), true)}</div>`}
          <div class="card list">
            ${this._counter(t.countInterval, interval, [1, 60], t.everyDays(interval), (value) => this._set({ interval: value }))}
            ${this._counter(t.countFeed, own.feed, [0, 26], t.everyWeeks(own.feed), (feed) => change({ feed }))}
            ${this._counter(t.countMin, own.min, [0, own.max - 10], this._degrees(own.min), (min) => change({ min }))}
            ${this._counter(t.countMax, own.max, [own.min + 10, 45], this._degrees(own.max), (max) => change({ max }))}
          </div>
          ${id ? this._main(t.save, save) : this._main(t.next, () => this._loadSensors({ sensor: null }))}`,
      };
    }

    async _loadSensors(values) {
      await this._do(async () => {
        const sensors = await this._call('sensors');
        this._next('sensor', { ...values, sensors });
      });
    }

    async _openSensors(plant) {
      await this._do(async () => {
        this._sheet = { step: 'sensor', back: [], plant: plant.id, sensors: await this._call('sensors') };
      });
    }

    _step_sensor({ plant: id, sensors }) {
      const { t } = this;
      const plant = id && this._plantOf(id);
      const free = (sensor) => !sensor.used_by || sensor.used_by === id;
      const pick = (sensor) => {
        const chosen = sensor?.entity_id ?? null;
        if (!plant) return this._next('room', { sensor: chosen, near: sensor?.area_id ?? null });
        if (chosen === plant.sensor) return this._shut();
        const action = () => this._call('update', { plant: id, sensor: chosen });
        if (!plant.calibrated) return this._finish(action, t.saved);
        return chosen ? this._ask({ title: t.changeSensorTitle, text: t.changeSensorText, label: t.changeSensor, action }) : this._ask({ title: t.dropSensorTitle, text: t.dropSensorText, label: t.dropSensor, action });
      };
      const sub = (sensor) => {
        if (id && sensor.used_by === id) return t.sensorHere;
        if (!free(sensor)) return t.sensorUsed(this._plantOf(sensor.used_by)?.name ?? '?');
        return sensor.value === null ? t.sensorSilent : t.sensorFree(this._percent(Math.round(sensor.value)));
      };
      return {
        title: t.sensorTitle,
        body: html`${sensors.length ? nothing : html`<p>${t.noSensors}</p>`}
          <div class="pick">
            ${[...sensors].sort((a, b) => free(b) - free(a)).map((sensor) => this._choice(disc('sensor'), sensor.name, sub(sensor), () => pick(sensor), { disabled: !free(sensor), on: plant ? plant.sensor === sensor.entity_id : undefined }))}
            ${this._choice(disc('calendar'), t.sensorNone, t.sensorNoneSub, () => pick(null), { on: plant ? !plant.sensor : undefined })}
          </div>`,
      };
    }

    // --- Room and place

    _step_room({ plant: id, near }) {
      const { t } = this;
      const here = id && this._plantOf(id).area_id;
      const areas = Object.values(this.hass.areas).sort((a, b) => (b.area_id === near) - (a.area_id === near) || a.name.localeCompare(b.name, this.lang));
      const none = () => (id ? this._finish(() => this._call('update', { plant: id, area_id: null, cell: null, spot: null }), t.saved) : this._next('ready', { area_id: null, cell: null, spot: null }));
      return {
        title: t.roomTitle,
        body: html`<div class="pick">
          ${areas.map((area) => this._choice(disc('room'), area.name, this._data.rooms[area.area_id] ? t.roomKnown : t.roomNew, () => this._intoRoom(area.area_id), { hint: near === area.area_id ? t.roomSensor : undefined, on: id ? here === area.area_id : undefined }))}
          ${this._choice(disc('none'), t.roomNone, t.roomNoneSub, none, { on: id ? !here : undefined })}
        </div>`,
      };
    }

    _intoRoom(area_id) {
      // A place in one room means nothing in another one.
      if (this._data.rooms[area_id]) this._next('place', { area_id, cell: null, stand: null });
      else this._next('door', { area_id, layout: emptyLayout, cell: null, stand: null });
    }

    _openPlace(plant, cell = plant.cell) {
      const room = this._data.rooms[plant.area_id];
      const step = !plant.area_id || !this.hass.areas[plant.area_id] ? 'room' : room ? 'place' : 'door';
      this._sheet = { step, back: [], plant: plant.id, area_id: plant.area_id, layout: emptyLayout, cell, stand: cell === plant.cell && plant.spot ? standOf(plant.spot) : null };
    }

    // The plan to tap on, for a new room and for changing one.
    _drawing(layout, loose = false) {
      return drawing({
        t: this.t,
        windows: windowsOf(layout),
        door: layout.door,
        loose,
        toggle: (spot) => this._set({ layout: toggleSpot(this._sheet.layout, spot) }),
        place: (door) => this._set({ layout: { ...this._sheet.layout, door } }),
      });
    }

    // The door comes first: from there one looks into the room when answering everything else.
    _step_door({ area_id, layout }) {
      const { t } = this;
      const go = (door) => this._next('windows', { layout: { ...this._sheet.layout, door } });
      return {
        title: t.doorTitle,
        once: t.onceRoom(this._roomName(area_id)),
        body: html`<p class="steady">${t.doorText}</p>${drawing({ t, windows: windowsOf(layout), door: layout.door, loose: true, place: go })}
          ${layout.door === null ? nothing : this._main(t.next, () => go(layout.door))}
          ${this._second(t.doorNone, () => go(null))}`,
      };
    }

    _openFacing(layout) {
      this._next('facing', { spot: guessed(layout)[0] ?? layout.spots[0] });
    }

    _step_windows({ area_id, layout }) {
      const { t } = this;
      return {
        title: t.windowsTitle,
        once: t.onceRoom(this._roomName(area_id)),
        body: html`<p class="steady">${layout.door === null ? '' : `${t.windowsDoor} `}${t.windowsText}</p>${this._drawing(layout)}
          ${layout.spots.length ? this._main(t.next, () => this._openFacing(layout)) : this._second(t.windowNone, () => this._next('heat'))}`,
      };
    }

    // One window after the other. What was confirmed stays, whatever is chosen for the next one.
    _step_facing({ layout, spot, single }) {
      const { t } = this;
      const windows = windowsOf(layout);
      const faces = windows.find(([other]) => other === spot)[1];
      const groups = joined(windows.map(([other]) => [other, null]));
      const many = groups.length > 1;
      const at = groups.findIndex(({ spots }) => spots.includes(spot));
      const open = guessed(layout);
      const sure = !open.includes(groups[at].spots[0]);
      const turn = (degrees) => turnWindow(layout, spot, degrees);
      const rest = open.filter((other) => !groups[at].spots.includes(other));
      const confirm = () => {
        this._set({ layout: sure ? layout : turn(faces) });
        if (rest.length) this._set({ spot: rest.find((other) => other > spot) ?? rest[0] });
        else if (single) this._stepBack();
        else this._next('heat');
      };
      const measure = async () => {
        // Has to be the first thing after the tap, or an iPhone does not ask.
        const allowed = await askForCompass();
        this._next('compass', { heading: allowed ? undefined : null, refused: !allowed });
      };
      const direction = faces === null ? '' : t.directions[faces / 45];
      return {
        title: t.facingTitle,
        once: many ? t.facingCount(at + 1, groups.length) : undefined,
        body: html`<p>${t.facingText}${many ? ` ${t.facingStays}` : ''}</p>
          <div class="facing">${pointing({ t, windows, open, door: layout.door, spot, choose: (other) => this._set({ spot: other }) })}
            <div class="rose" role="group" aria-label=${t.facingTitle}>${[7, 0, 1, 6, null, 2, 5, 4, 3].map((n) => (n === null ? html`<span style="transform:rotate(${faces ?? 0}deg)">${faces === null ? nothing : icon('needle')}</span>` : html`<button aria-label=${t.directions[n]} aria-pressed=${String(faces === n * 45)} @click=${() => this._set({ layout: turn(n * 45) })}>${t.short[n]}</button>`))}</div></div>
          ${hasCompass() ? html`<button class="pill wide" @click=${measure}>${icon('compass')}${t.compassGo}</button>` : nothing}
          <small class="says" role="status">${faces === null ? (needsHttps() ? t.compassHttps : t.compassElse) : sure ? t.facingDone(direction) : t.facingGuess(direction)}</small>
          ${this._main(rest.length ? t.facingNext : single ? t.done : t.next, confirm, faces === null)}`,
      };
    }

    _step_compass({ layout, spot, heading, refused }) {
      const { t } = this;
      const take = () => {
        this._set({ layout: turnWindow(layout, spot, heading) });
        this._stepBack();
      };
      return {
        title: t.compassTitle,
        body: heading === null
          ? html`<p role="alert">${refused ? t.compassRefused : t.compassNone}</p>${this._main(t.goBack, () => this._stepBack())}`
          : html`<div class="hold">${pointing({ t, windows: windowsOf(layout), open: guessed(layout), door: layout.door, spot })}<p>${t.compassText}</p></div>
              <blattwerk-compass .t=${t} @heading=${(e) => this._set({ heading: e.detail })}></blattwerk-compass>
              ${this._main(t.compassTake, take, heading === undefined)}
              <small>${t.compassHint}</small>`,
      };
    }

    _step_heat({ area_id, layout }) {
      const { t } = this;
      const name = this._roomName(area_id);
      const pick = async (heating) => {
        const room = { windows: windowsOf(layout), heating, door: layout.door };
        const saved = await this._do(() => this._call('room', { area_id, ...room }));
        if (!saved) return;
        // The server tells everybody, but the next step needs it at once.
        this._data = { ...this._data, rooms: { ...this._data.rooms, [area_id]: { ...this._data.rooms[area_id], ...room } } };
        this._next('place');
      };
      return {
        title: t.heatTitle(name),
        once: t.onceRoom(name),
        body: html`<div class="pick">${Object.entries(t.heatings).map(([key, label]) => this._choice(disc(HEAT_ICONS[key]), label, key === 'other' ? t.heatOther : '', () => pick(key), { hint: key === this._data.heating ? t.heatHouse : undefined }))}</div>`,
      };
    }

    _needOf({ plant, species, own }) {
      return plant ? this._need(this._plantOf(plant)) : own?.light ?? this._species.get(species)?.light;
    }

    // Where the pot stands on the plan now: chosen, or the best place.
    _standing(sheet) {
      const room = this._data.rooms[sheet.area_id];
      const need = this._needOf(sheet) ?? 'half';
      const grid = this._grid(room.windows, need, sheet.area_id);
      const cell = sheet.cell ?? grid?.best ?? (grid ? MIDDLE : null);
      const stands = cell === null ? ['ground', 'raised'] : standsAt(room.windows, cell);
      const stand = stands.includes(sheet.stand) ? sheet.stand : stands[0] === 'sill' ? 'sill' : 'raised';
      return { room, grid, cell, stands, stand, spot: spotOf(stand, room.heating) };
    }

    _step_place(sheet) {
      const { t } = this;
      const { plant: id, area_id } = sheet;
      const { room, grid, cell, stands, stand, spot } = this._standing(sheet);
      const plant = id && this._plantOf(id);
      const best = grid && grid.best !== null && cell !== grid.best && !grid.cells[cell].fits && grid.cells[grid.best].fits;
      const verdict = grid ? t.verdict[grid.cells[cell].kind] : t.counting;
      const save = () => {
        if (!id) return this._next('ready', { cell, spot });
        return this._finish(() => this._call('update', { plant: id, cell, spot, ...(area_id === plant.area_id ? {} : { area_id }) }), t.saved);
      };
      return {
        title: t.placeTitle,
        body: html`<p>${!room.windows.length ? t.placeLamp : sheet.cell === null ? t.placeBest : t.placeNow}</p>
          ${plan({ t, windows: room.windows, door: room.door, cells: grid?.cells, cell, label: cell === null ? t.counting : t.planPlant(this._placeName(room.windows, cell), verdict), pick: (next) => this._set({ cell: next }) })}
          ${this._verdict(room, cell ?? MIDDLE, grid)}
          ${best ? this._second(t.placeShowBest, () => this._set({ cell: grid.best })) : nothing}
          ${this._segments(stands.map((key) => [key, t.stands[key]]), stand, (key) => this._set({ stand: key }))}
          ${spot === 'floor_heated' || spot === 'sill_radiator' ? html`<p>${t.spotWarm[spot]}</p>` : nothing}
          ${room.light || !room.windows.length ? nothing : html`<small>${t.placeHint}</small>`}
          ${this._main(t.placeOk, save, cell === null)}
          ${id && sheet.back.at(-1) !== 'room' ? this._second(t.placeOther, () => this._next('room')) : nothing}`,
      };
    }

    _step_ready(sheet) {
      const { t } = this;
      const { species, own, watering, sensor, area_id, cell, spot, interval } = sheet;
      const name = own ? sheet.name.trim() : uniqueName(this._species.get(species)[this.lang], this._data.plants);
      const add = (watered) => {
        const usual = this._catalog.watering[watering].interval;
        return this._finish(() => this._call('add', { name, species, watering, sensor, area_id, spot, cell, watered, ...(own ? { own, interval: interval === usual ? null : interval } : {}) }), watered ? t.addedWatered(name) : t.addedLater);
      };
      return {
        title: t.readyTitle(name),
        body: html`<div class="stage">${pot(own?.picture ?? pictureOf(species))}</div>
          <p>${sensor ? t.readySensor : t.readyCalendar}</p>
          ${this._main(t.readyWatered, () => add(true), false, 'drop')}
          ${this._second(t.readyLater, () => add(false))}`,
      };
    }

    _openRoom(area_id) {
      const { windows, heating, door } = this._data.rooms[area_id];
      this._sheet = { step: 'change', back: [], single: true, area_id, layout: layoutOf(windows, door), heating };
    }

    _step_change({ area_id, layout, heating }) {
      const { t } = this;
      const before = this._data.rooms[area_id];
      const windows = windowsOf(layout);
      const unknown = windows.length > 0 && layout.top === null;
      return {
        title: t.rowRoom(this._roomName(area_id)),
        body: html`<p>${layout.door === null ? t.doorMissing : t.windowsDoor} ${t.windowsText}</p>${this._drawing(layout, true)}
          ${windows.length ? html`<div class="pick">${this._choice(disc('compass', guessed(layout).length ? 'warn' : undefined), t.rowFacing, unknown ? t.facingMissing : guessed(layout).length ? t.facingOpen : this._facings(windows), () => this._openFacing(layout))}</div>` : html`<p>${t.windowsOf('')}</p>`}
          ${before.light && String(windows) !== String(before.windows) ? html`<p>${t.windowsForget}</p>` : nothing}
          <div class="field"><b>${t.heating}</b><div class="pick two">${Object.entries(t.heatings).map(([key, label]) => this._choice(disc(HEAT_ICONS[key]), label, '', () => this._set({ heating: key }), { on: heating === key }))}</div></div>
          ${this._main(t.save, () => this._finish(() => this._call('room', { area_id, windows, heating, door: layout.door }), t.saved), unknown)}`,
      };
    }

    // --- Measuring the light

    async _openMeasure(plant) {
      if (plant.cell === null || !this._data.rooms[plant.area_id]) return this._openPlace(plant);
      if (this._data.measuring?.state === 'running') return this._openMeasuring();
      return this._do(async () => {
        this._sheet = { step: 'with', back: [], plant: plant.id, sensors: await this._call('light_sensors') };
      });
    }

    _lux(value) {
      return value === null ? this.t.measureSilent : `${Math.round(value).toLocaleString(this.lang)} Lux`;
    }

    _step_with({ plant: id, sensors }) {
      const { t } = this;
      const lux = sensors.filter((sensor) => sensor.lux);
      const pick = (sensor) =>
        this._do(async () => {
          const automations = await this._call('automations', { sensor: sensor.entity_id });
          const others = sensors.filter((other) => other.entity_id !== sensor.entity_id);
          this._next(automations.some((automation) => automation.on) ? 'pause' : 'lay', { sensor: sensor.entity_id, automations, pause: automations.filter((automation) => automation.on).map((automation) => automation.entity_id), others, outdoors: outdoorSensor(others)?.entity_id ?? null });
        });
      return {
        title: t.measureTitle,
        body: html`<p>${lux.length ? t.measureText : t.measureNone}</p><div class="pick">${lux.map((sensor) => this._choice(disc(sensor.motion ? 'eye' : 'sun'), sensor.name, (sensor.motion ? t.measureMotion : t.measureLight)(this._lux(sensor.value)), () => pick(sensor)))}</div>${lux.length ? nothing : this._second(t.close, () => this._shut())}`,
      };
    }

    _step_pause({ automations, pause }) {
      const { t } = this;
      const toggle = (id) => this._set({ pause: pause.includes(id) ? pause.filter((other) => other !== id) : [...pause, id] });
      return {
        title: t.pauseTitle,
        body: html`<p>${t.pauseText}</p>
          <div class="card list">${automations.map(({ entity_id, name, on }) => html`<button role="switch" aria-checked=${String(pause.includes(entity_id))} ?disabled=${!on} @click=${() => toggle(entity_id)}><span class="x"><b>${name}</b><small>${!on ? t.pauseOff : pause.includes(entity_id) ? t.pauseYes : t.pauseNo}</small></span>${on ? html`<span class="switch"></span>` : nothing}</button>`)}</div>
          <p>${t.pauseAfter}</p>
          ${this._main(pause.length ? t.pauseGo : t.pauseSkip, () => this._next('lay'))}`,
      };
    }

    _step_lay({ plant: id, sensor, pause, others, outdoors }) {
      const { t } = this;
      const start = async () => {
        if (await this._do(() => this._call('measure', { plant: id, sensor, outdoors, pause }))) this._sheet = { step: 'measuring', back: [], plant: id };
      };
      return {
        title: t.layTitle,
        body: html`<div class="card pad">${measuringPicture(this._picture(this._plantOf(id)))}</div>
          <p>${t.layText}</p><p>${t.layLamps}</p>
          ${others.length ? html`<label class="field"><b>${t.layOutdoors}</b><select @change=${(e) => this._set({ outdoors: e.target.value || null })}><option value="" ?selected=${!outdoors}>${t.layOutdoorsNone}</option>${others.map((other) => html`<option value=${other.entity_id} ?selected=${outdoors === other.entity_id}>${other.name}</option>`)}</select></label><small>${t.layOutdoorsText}</small>` : nothing}
          ${this._main(t.layGo, start)}`,
      };
    }

    _openMeasuring() {
      const { measuring } = this._data;
      this._sheet = { step: measuring.state === 'running' ? 'measuring' : 'measured', back: [], plant: measuring.plant, cell: null, area_id: measuring.area_id, stand: null };
    }

    _step_measuring({ plant: id }) {
      const { t } = this;
      const measuring = this._data.measuring;
      if (!measuring) return { title: t.light, body: html`<p>${t.counting}</p>` };
      if (measuring.state !== 'running') return this._step_measured({ plant: id, cell: null, area_id: measuring.area_id, stand: null });
      const { day, part, preview, paused } = measuring;
      const percent = preview === null ? null : Math.round(preview * 100);
      const stop = () => this._finish(() => this._call('measure_stop'), paused.length ? t.measuringStoppedOn : t.measuringStopped);
      return {
        title: t.measuringDay(day),
        body: html`<span class="way big" role="progressbar" aria-valuenow=${Math.round(part * 100)} aria-valuemin="0" aria-valuemax="100" aria-label=${t.rowMeasure}><i style="width:${Math.max(2, part * 100)}%"></i></span>
          <p>${percent === null ? (part >= 1 ? t.measuringLong : t.measuringNothing) : day === 1 ? t.measuringFirst(percent) : t.measuringThen(percent)}</p>
          <p>${t.measuringGoesOn}${paused.length ? ` ${t.measuringPaused(t.andList(paused))}` : ''}</p>
          ${this._main(t.done, () => this._shut())}
          ${this._second(t.measuringStop, stop)}`,
      };
    }

    _step_measured(sheet) {
      const { t } = this;
      const measuring = this._data.measuring;
      const plant = this._plantOf(sheet.plant);
      const away = () => this._call('measure_stop');
      if (!measuring || measuring.state === 'failed' || plant.area_id !== measuring.area_id || plant.cell === null) {
        return { title: t.measureFailed, body: html`<p>${t.measureFailedText}</p>${measuring?.paused.length ? html`<p>${t.measuredOn}: ${t.andList(measuring.paused)}.</p>` : nothing}${this._main(t.done, () => this._finish(away))}` };
      }
      const { room, grid, cell, spot } = this._standing({ ...sheet, cell: sheet.cell ?? plant.cell, stand: sheet.cell === null && plant.spot ? standOf(plant.spot) : null });
      const best = grid && grid.best !== null && !grid.cells[cell].fits && grid.cells[grid.best].fits;
      const moved = cell !== plant.cell;
      const save = () =>
        this._finish(async () => {
          await away();
          if (moved) await this._call('update', { plant: plant.id, cell, spot });
        }, t.saved);
      return {
        title: !grid || grid.cells[plant.cell].fits ? t.measuredFits : t.measuredNot,
        body: html`<p>${t.measuredText(Math.round(measuring.share * 100), this._roomName(measuring.area_id))}</p>
          <div class="note">${disc('check', 'good')}<span class="x">${measuring.paused.length ? html`<b>${t.measuredOn}</b><small>${t.measuredOnSub(t.andList(measuring.paused))}</small>` : html`<b>${t.measuredBack}</b>`}</span></div>
          ${plan({ t, windows: room.windows, door: room.door, cells: grid?.cells, cell, label: grid ? t.planPlant(this._placeName(room.windows, cell), t.verdict[grid.cells[cell].kind]) : t.counting, pick: (next) => this._set({ cell: next }) })}
          ${this._verdict(room, cell, grid)}
          ${best ? html`${this._main(t.placeShowBest, () => this._set({ cell: grid.best }))}${this._second(moved ? t.measuredMove : t.measuredStay, save)}` : this._main(moved ? t.measuredMove : t.done, save)}`,
      };
    }

    // --- Reminders

    _openReminder(plant, reminder) {
      const fresh = { text: '', kind: 'weekly', days: [(new Date().getDay() + 6) % 7], date: dayAfter(1), time: '18:00' };
      const { text, kind, days, date, time } = reminder ?? fresh;
      this._sheet = { step: 'remind', back: [], plant: plant.id, reminder: reminder?.id ?? null, text, kind, days, date, time };
    }

    _step_remind({ plant, reminder, text, kind, days, date, time }) {
      const { t } = this;
      const dated = kind === 'once' || kind === 'monthly';
      const ready = text.trim() && date && time && (kind !== 'weekly' || days.length);
      const phones = this._data.house?.phones.length;
      const save = () => this._finish(() => this._call('remind', { reminder, plant, text: text.trim(), kind, days, date, time }), t.saved);
      const when = ready && this._repeats({ kind, days, date, time });
      return {
        title: reminder ? t.remindChange : t.remindTitle,
        body: html`<div class="field"><input maxlength="40" autocomplete="off" placeholder=${t.remindExample} aria-label=${t.remindTitle} .value=${text} @input=${(e) => this._set({ text: e.target.value })} />
            <div class="ideas">${t.remindIdeas.map((idea) => html`<button class="pill" aria-pressed=${String(text === idea)} @click=${() => this._set({ text: idea })}>${idea}</button>`)}</div></div>
          <div class="field"><b>${t.remindOften}</b>${this._segments(Object.entries(t.kinds), kind, (key) => this._set({ kind: key }), true)}
            ${kind === 'weekly' ? html`<div class="days">${[0, 1, 2, 3, 4, 5, 6].map((day) => html`<button aria-pressed=${String(days.includes(day))} aria-label=${this._weekday(day)} @click=${() => this._set({ days: days.includes(day) ? days.filter((other) => other !== day) : [...days, day] })}>${this._weekday(day, 'short').slice(0, 2)}</button>`)}</div>` : nothing}</div>
          <div class=${dated ? 'pair' : ''}>
            ${dated ? html`<label class="field"><b>${kind === 'monthly' ? t.remindFirst : t.remindOn}</b><input type="date" min=${dayAfter(0)} .value=${date} @input=${(e) => this._set({ date: e.target.value })} /></label>` : nothing}
            <label class="field"><b>${t.remindTime}</b><input type="time" .value=${time} @input=${(e) => this._set({ time: e.target.value })} /></label>
          </div>
          <p role="status">${ready ? (phones ? t.remindPhone(when) : t.remindPage(when)) : t.remindMissing}</p>
          ${this._main(t.save, save, !ready)}
          ${reminder ? this._second(t.remindDelete, () => this._finish(() => this._call('reminder_delete', { reminder }), t.remindDeleted)) : nothing}`,
      };
    }

    // --- Name, limit, questions and the care guide

    _step_name({ plant: id, name }) {
      const { t } = this;
      const plant = this._plantOf(id);
      const species = this._species.get(plant.species);
      return {
        title: t.rowName,
        body: html`<label class="field"><b>${t.name}</b><input maxlength="80" autocomplete="off" .value=${name} @input=${(e) => this._set({ name: e.target.value })} /></label>
          <div class="pick">${this._choice(pot(this._picture(plant)), species ? species[this.lang] : t.own, species?.bot ?? t.ownTitle, () => this._next('sp', { query: '' }), { hint: t.species })}</div>
          ${this._main(t.save, () => this._finish(() => this._call('update', { plant: id, name }), t.saved), !name.trim())}`,
      };
    }

    _changeSpecies(species) {
      const { t } = this;
      const { plant: id, name } = this._sheet;
      const plant = this._plantOf(id);
      const action = () => this._call('update', { plant: id, species: species.id, ...(name.trim() && name !== plant.name ? { name } : {}) });
      if (plant.calibrated && species.water === 'calendar') this._ask({ title: t.dropSensorTitle, text: t.dropSensorText, label: t.dropSensor, action });
      else this._finish(action, t.saved);
    }

    _openLimit(plant) {
      this._sheet = { step: 'limit', back: [], plant: plant.id, value: plant.sensor ? plant.threshold : plant.interval };
    }

    _step_limit({ plant: id, value }) {
      const { t } = this;
      const plant = this._plantOf(id);
      const usual = this._catalog.watering[plant.watering][plant.sensor ? 'threshold' : 'interval'];
      const shown = (number) => (plant.sensor ? this._percent(number) : t.days(number));
      const save = () => this._finish(() => this._call('update', { plant: id, [plant.sensor ? 'threshold' : 'interval']: value === usual ? null : value }), t.saved);
      return {
        title: t.limitTitle,
        body: html`<p>${plant.sensor ? t.thresholdText : t.intervalText}</p>
          ${plant.sensor
            ? html`<div class="big" aria-live="polite">${shown(value)}</div><input type="range" min="5" max="90" step="5" aria-label=${t.rowLimit} .value=${String(value)} @input=${(e) => this._set({ value: Number(e.target.value) })} />`
            : html`<div class="card list">${this._counter(t.rowLimit, value, [1, 60], t.everyDays(value), (next) => this._set({ value: next }))}</div>`}
          ${value === usual ? nothing : this._second(t.standard(shown(usual)), () => this._set({ value: usual }))}
          ${this._main(t.save, save)}`,
      };
    }

    _step_ask({ question }) {
      const { t } = this;
      return {
        title: question.title,
        body: html`<p>${question.text}</p>
          <button class="pill wide ${question.danger ? 'danger' : 'main'}" ?disabled=${this._busy} @click=${() => this._finish(question.action)}>${question.label}</button>
          ${this._second(t.cancel, () => this._shut())}`,
      };
    }

    _step_guide({ plant: id }) {
      const { t } = this;
      const species = this._species.get(this._plantOf(id).species);
      const calendar = species.water === 'calendar';
      const end = species.mix === 'bog' ? t.guideWaterBog : calendar ? t.guideWaterTank : t.guideWaterEnd;
      const part = (name, color, title, ...text) => html`<section class="part">${disc(name, color)}<b>${title}</b>${text.filter(Boolean).map((line) => html`<p>${line}</p>`)}</section>`;
      return {
        title: t.guideOf(species[this.lang]),
        body: html`<p><i>${species.bot}</i></p>
          ${part('leaf', 'good', t.guideTip, species['tip_' + this.lang])}
          ${part('drop', 'blue', t.guideWater, t.guideWaterText[species.water], calendar ? null : t.guideMoisture(this._catalog.watering[species.water].threshold), end)}
          ${part('sun', 'light', t.guideLight, t.guideLightText[species.light])}
          ${part('warmth', 'warn', t.guideWarmth, t.guideWarmthText(this._range(species.soil.slice(1)), this._degrees(species.soil[0])), species.soil[0] > 0 ? t.guideWarmthCold : null, species.rest ? t.guideRest(this._range(species.rest)) : null)}
          ${part('air', 'blue', t.guideAir, t.guideAirText[species.air])}
          ${part('feed', 'good', t.guideFeed, species.feed ? t.guideFeedText(species.feed) : t.guideFeedNever)}
          ${part('cut', 'good', t.guidePrune, t.guidePruneText[species.prune])}
          ${part('pot', 'warn', t.guideSoil, t.guideMix[species.mix], species.mix === 'none' ? null : t.guideRepot(species.repot))}
          ${part('paw', species.pets === 'safe' ? 'good' : 'red', t.guidePets, t.pet[species.pets ?? 'unknown'])}`,
      };
    }
  };
