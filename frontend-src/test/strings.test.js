import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { drawings } from '../src/drawings.js';
import { pictureOf, pictures } from '../src/pictures.js';
import { languages, strings } from '../src/strings.js';

const shape = (o) => Object.entries(o).map(([k, v]) => [k, typeof v, typeof v === 'object' ? shape(v) : typeof v === 'function' ? v.length : 0]);

test('both languages have the same texts', () => assert.deepEqual(shape(languages.de), shape(languages.en)));
test('falls back to English', () => {
  assert.equal(strings('de-CH'), languages.de);
  assert.equal(strings('fr'), languages.en);
});

const python = (file) => readFileSync(new URL(`../../custom_components/blattwerk/${file}.py`, import.meta.url), 'utf8');

test('every spot, heating and way of cutting has a text', () => {
  const known = (name, file = 'room_logic') => python(file).match(new RegExp(`^${name} = \\((.*)\\)`, 'm'))[1].match(/\w+/g);
  for (const t of Object.values(languages)) {
    assert.deepEqual(Object.keys(t.spots), known('SPOTS'));
    assert.deepEqual(Object.keys(t.heatings), known('HEATINGS'));
    assert.deepEqual(Object.keys(t.guidePruneText), known('PRUNING', 'care'));
    assert.deepEqual(Object.keys(t.kinds), known('KINDS', 'reminders'));
    for (const task of known('TASKS', 'care')) assert.ok(task === 'prune' || t.tasks[task], task);
  }
});

test('every refusal of the server has a text', () => {
  const reasons = new Set([...python('plants').matchAll(/PlantError\("(\w+)"\)/g), ...python('plantbook').matchAll(/"(book_\w+)"/g), ...python('photo').matchAll(/"(photo_\w+)"/g)].map(([, reason]) => reason));
  assert.ok(reasons.size > 19);
  for (const t of Object.values(languages)) for (const reason of reasons) assert.ok(t.errors[reason], reason);
});

test('every direction and every spot has a name', () => {
  for (const t of Object.values(languages)) assert.deepEqual([t.directions, t.short, t.windowNames, t.spotNames].map((names) => names.length), [8, 8, 8, 12]);
});

test('every picture has a name', () => {
  for (const t of Object.values(languages)) assert.deepEqual(Object.keys(t.pictures), pictures);
});

test('every value of the catalogue has a text in the care guide', () => {
  const catalog = JSON.parse(readFileSync(new URL('../../custom_components/blattwerk/catalog.json', import.meta.url)));
  for (const t of Object.values(languages)) {
    for (const { id, water, light, air, mix, pets, prune } of catalog) {
      const texts = [t.guideWaterText[water], t.guideLightText[light], t.airIdeal[air], t.guideAirText[air], t.guideMix[mix], t.pet[pets ?? 'unknown'], t.guidePruneText[prune], t.needs[light], drawings[pictureOf(id)]];
      assert.ok(texts.every(Boolean), id);
    }
  }
});

test('there are 100 drawings, and each one is whole', () => {
  const catalog = JSON.parse(readFileSync(new URL('../../custom_components/blattwerk/catalog.json', import.meta.url)));
  const known = new Set(catalog.map(({ id }) => id));
  assert.equal(Object.keys(drawings).length, 100);
  for (const [id, { up, over }] of Object.entries(drawings)) {
    assert.ok(known.has(id), id);
    const picture = (up?.() ?? '') + (over?.() ?? '');
    assert.ok(picture.length > 200 && !/NaN|undefined|null|\[object/.test(picture), id);
    assert.equal(picture.split('<g').length, picture.split('</g>').length, id);
  }
});
