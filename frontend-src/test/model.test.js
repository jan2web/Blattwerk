import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { byRoom, chartPieces, count, daysHere, daysUntil, degrees, searchSpecies, spotsFor, uniqueName } from '../src/model.js';

const catalog = JSON.parse(readFileSync(new URL('../../custom_components/blattwerk/catalog.json', import.meta.url)));
const first = (query, lang = 'de') => searchSpecies(catalog, query, lang)[0]?.[lang];

test('finds plants by any name', () => {
  assert.equal(first('monst'), 'Monstera');
  assert.equal(first('fensterblatt'), 'Monstera');
  assert.equal(first('glucksfeder'), 'Glücksfeder');
  assert.equal(first('GLÜCKSK'), 'Glückskastanie');
  assert.equal(first('Gluecksfeder'), 'Glücksfeder');
  assert.equal(first('sansev'), 'Bogenhanf');
  assert.equal(first('zamioculcas'), 'Glücksfeder');
  assert.equal(first('snake plant', 'en'), 'Snake plant');
  assert.equal(first('basil', 'en'), 'Basil');
  assert.ok(searchSpecies(catalog, 'palme', 'de').length > 5);
  assert.deepEqual(searchSpecies(catalog, 'xyzxyz', 'de'), []);
  assert.equal(searchSpecies(catalog, '  ', 'de').length, catalog.length);
});

test('groups by room, plants without one last', () => {
  const plants = [
    { name: 'B', area_id: 'k', state: 'good' },
    { name: 'C', area_id: null, state: 'good' },
    { name: 'A', area_id: 'k', state: 'thirsty' },
    { name: 'D', area_id: 'gone', state: 'good' },
    { name: 'E', area_id: 'b', state: 'good' },
  ];
  const rooms = byRoom(plants, { k: { name: 'Küche' }, b: { name: 'Bad' } }, 'Ohne Raum', 'de');
  assert.deepEqual(rooms.map((r) => [r.name, r.plants.map((p) => p.name).join('')]), [['Bad', 'E'], ['Küche', 'AB'], ['Ohne Raum', 'CD']]);
  assert.equal(count(plants, 'thirsty'), 1);
});

test('suggests a free name', () => {
  const plants = [{ name: 'Monstera' }, { name: 'monstera 2' }];
  assert.equal(uniqueName('Monstera', plants), 'Monstera 3');
  assert.equal(uniqueName('Aloe', plants), 'Aloe');
});

test('counts days across the change to summer time', () => {
  assert.equal(daysUntil('2027-03-29', new Date(2027, 2, 27, 23, 59)), 2);
  assert.equal(daysUntil('2027-01-01', new Date(2026, 11, 31, 0, 1)), 1);
});

test('the line breaks where the sensor was silent', () => {
  const hour = 3600;
  const now = 30 * 24 * hour;
  const at = (h) => [now - h * hour, 50];
  assert.deepEqual(chartPieces([at(500), at(40), at(39), at(20), at(1)], now).map((p) => p.length), [2, 1, 1]);
  assert.deepEqual(chartPieces([], now), []);
});

test('days of the calendar in this room', () => {
  const days = (interval, demand) => daysHere({ interval, room: { demand } });
  assert.equal(days(10, 100), 10);
  assert.equal(days(10, 145), 7);
  assert.equal(days(14, 50), 28);
  assert.equal(days(1, 160), 1);
});

test('temperatures in the unit of Home Assistant', () => {
  assert.equal(degrees(18.4), '18 °C');
  assert.equal(degrees(-5), '−5 °C');
  assert.equal(degrees(20, '°F'), '68 °F');
});

test('offers only spots that fit the heating', () => {
  assert.deepEqual(spotsFor('floor'), ['floor_heated', 'sill', 'raised']);
  assert.deepEqual(spotsFor('radiators'), ['floor', 'sill_radiator', 'sill', 'raised']);
  assert.deepEqual(spotsFor('other'), ['floor', 'sill', 'raised']);
  assert.equal(spotsFor('both').length, 5);
  assert.equal(spotsFor(null).length, 5);
  assert.ok(spotsFor('floor', 'sill_radiator').includes('sill_radiator'));
});
