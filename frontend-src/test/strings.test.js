import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { languages, strings } from '../src/strings.js';

const shape = (o) => Object.entries(o).map(([k, v]) => [k, typeof v, typeof v === 'object' ? shape(v) : typeof v === 'function' ? v.length : 0]);

test('both languages have the same texts', () => assert.deepEqual(shape(languages.de), shape(languages.en)));
test('falls back to English', () => {
  assert.equal(strings('de-CH'), languages.de);
  assert.equal(strings('fr'), languages.en);
});

test('every spot and heating has a text', () => {
  const source = readFileSync(new URL('../../custom_components/blattwerk/room_logic.py', import.meta.url), 'utf8');
  const known = (name) => source.match(new RegExp(`^${name} = \\((.*)\\)`, 'm'))[1].match(/\w+/g);
  for (const t of Object.values(languages)) {
    assert.deepEqual(Object.keys(t.spots), known('SPOTS'));
    assert.deepEqual(Object.keys(t.spotHint), known('SPOTS'));
    assert.deepEqual(Object.keys(t.heatings), known('HEATINGS'));
  }
});

test('every value of the catalogue has a text in the care guide', () => {
  const catalog = JSON.parse(readFileSync(new URL('../../custom_components/blattwerk/catalog.json', import.meta.url)));
  for (const t of Object.values(languages)) {
    for (const { id, water, light, air, mix, pets } of catalog) {
      const texts = [t.guideWaterText[water], t.lightIdeal[light], t.guideLightText[light], t.airIdeal[air], t.guideAirText[air], t.guideMix[mix], t.pet[pets ?? 'unknown']];
      assert.ok(texts.every(Boolean), id);
    }
  }
});
