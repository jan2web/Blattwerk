import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { byRoom, careGroups, chartPieces, dayAfter, daysHere, daysUntil, degrees, emptyLayout, headingOf, joined, layoutOf, moveCell, nearestWindow, outdoorSensor, searchSpecies, spotOf, standOf, standsAt, steadier, toggleSpot, turnWindow, uniqueName, upcoming, warnings, windowAt, windowsOf } from '../src/model.js';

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

test('the plan knows its windows', () => {
  const [n, e, s] = [[1, 0], [4, 90], [7, 180]];
  assert.equal(windowAt([n, s], 3), n);
  assert.equal(windowAt([s], 3), undefined);
  assert.equal(windowAt([s], 56), undefined);
  assert.equal(windowAt([[8, 180]], 56)[0], 8);
  assert.equal(windowAt([e], 47), undefined);
  assert.equal(nearestWindow([n, e], 47), e);
  assert.deepEqual(standsAt([s], 60), ['sill', 'ground', 'raised']);
  assert.deepEqual(standsAt([s], 20), ['ground', 'raised']);
  assert.equal(moveCell(0, 'ArrowLeft'), 0);
  assert.equal(moveCell(0, 'ArrowDown'), 8);
  assert.equal(moveCell(63, 'ArrowRight'), 63);
  assert.equal(moveCell(5, 'a'), 5);
});

const draw = (...spots) => spots.reduce(toggleSpot, emptyLayout);

test('one window tells where all the others face', () => {
  const layout = draw(7, 10, 6);
  assert.deepEqual(windowsOf(layout), [[6, null], [7, null], [10, null]]);
  const turned = turnWindow(layout, 7, 135);
  assert.deepEqual(windowsOf(turned), [[6, 135], [7, 135], [10, 225]]);
  assert.deepEqual(joined(windowsOf(turned)), [{ spots: [6, 7], faces: 135 }, { spots: [10], faces: 225 }]);
  // Corrected at the same window, everything follows. A new window knows its direction at once.
  assert.deepEqual(windowsOf(toggleSpot(turnWindow(turned, 6, 180), 1)), [[1, 0], [6, 180], [7, 180], [10, 270]]);
});

test('a window in a slanted wall is changed alone', () => {
  const slanted = turnWindow(turnWindow(draw(1, 4, 7), 1, 0), 4, 135);
  assert.deepEqual(windowsOf(slanted), [[1, 0], [4, 135], [7, 180]]);
  // It stays when the room is turned, and what was saved can be changed later.
  assert.deepEqual(windowsOf(turnWindow(slanted, 1, 45)), [[1, 45], [4, 135], [7, 225]]);
  assert.deepEqual(layoutOf(windowsOf(slanted)), slanted);
  assert.deepEqual(turnWindow(slanted, 4, 90).own, {});
  assert.deepEqual(toggleSpot(slanted, 4).own, {});
  // Wider: the new part belongs to the same window.
  assert.deepEqual(windowsOf(toggleSpot(slanted, 5)), [[1, 0], [4, 135], [5, 135], [7, 180]]);
  assert.deepEqual(layoutOf([]), emptyLayout);
});

test('the compass of a phone', () => {
  assert.equal(headingOf({ webkitCompassHeading: 135, absolute: false, alpha: 7 }), 135);
  assert.equal(headingOf({ absolute: true, alpha: 270 }), 90);
  assert.equal(headingOf({ absolute: true, alpha: 0 }, 90), 90);
  assert.equal(headingOf({ absolute: false, alpha: 270 }), null);
  assert.equal(headingOf({ absolute: true, alpha: null }), null);
  assert.equal(steadier(null, 350), 350);
  assert.ok(Math.abs(steadier(350, 10, 0.5)) < 1e-9);
  assert.equal(Math.round(steadier(10, 350, 0.75)), 355);
});

test('spots fit the heating of the room', () => {
  assert.equal(spotOf('sill', 'radiators'), 'sill_radiator');
  assert.equal(spotOf('sill', 'floor'), 'sill');
  assert.equal(spotOf('ground', 'both'), 'floor_heated');
  assert.equal(spotOf('ground', 'other'), 'floor');
  for (const heating of ['radiators', 'floor', 'both', 'other']) for (const stand of ['sill', 'ground', 'raised']) assert.equal(standOf(spotOf(stand, heating)), stand);
});

test('one line for the same care of several plants', () => {
  const plants = [
    { name: 'A', care: [{ task: 'feed', final: false }, { task: 'prune', how: 'spring' }] },
    { name: 'B', care: [{ task: 'feed', final: false }] },
    { name: 'C', care: [{ task: 'feed', final: true }] },
  ];
  assert.deepEqual(careGroups(plants).map((g) => [g.kind, g.task, g.plants.map((p) => p.name).join('')]), [['feed', 'feed', 'AB'], ['spring', 'prune', 'A'], ['final', 'feed', 'C']]);
});

test('one warning for a room', () => {
  const plant = (name, area_id, hints, temperature, humidity = null) => ({ name, area_id, room: { hints, temperature, humidity, soil_guess: null, soil_temperature: null } });
  const found = warnings([plant('A', 'k', ['cold'], 9), plant('B', 'k', ['damp', 'cold'], 8, 80), plant('C', 'b', ['hot', 'dark'], 33)]);
  assert.deepEqual(found.map((w) => [w.kind, w.area_id, w.value, w.plants.length]), [['hot', 'b', 33, 1], ['cold', 'k', 8, 2], ['damp', 'k', 80, 1]]);
  assert.deepEqual(warnings([plant('A', 'k', ['cool'], 15)], ['cold']), []);
  const pot = { id: 'x', ...plant('D', 'k', ['cold'], 21) };
  pot.room.soil_temperature = 8;
  assert.deepEqual(warnings([pot, plant('A', 'k', ['cold'], 9)]).map((w) => [w.pot, w.value]), [[true, 8], [false, 9]]);
});

test('the next days in order', () => {
  const today = new Date(2026, 11, 30, 9);
  const plants = [
    { id: 'a', state: 'good', next: '2027-01-02' },
    { id: 'b', state: 'good', next: '2026-12-30' },
    { id: 'c', state: 'thirsty', next: '2026-12-29' },
    { id: 'd', state: 'good', next: null },
  ];
  const at = (id, plant, day, due = false) => ({ id, plant, due, time: '17:30', next: new Date(2026, 11, day, 17, 30).toISOString() });
  const found = upcoming(plants, [at('1', 'd', 30), at('2', 'a', 31, true), at('3', 'gone', 31)], today);
  assert.deepEqual(found.map((item) => [item.key, item.days]), [['r1', 0], ['nb', 1], ['na', 3]]);
  assert.equal(dayAfter(2, today), '2027-01-01');
});

test('guesses the sensor outdoors', () => {
  const sensors = ['Flur', 'Helligkeit außen', 'Bad'].map((name) => ({ name, entity_id: 'sensor.x' }));
  assert.equal(outdoorSensor(sensors)?.name, 'Helligkeit außen');
  assert.equal(outdoorSensor(sensors.slice(0, 1)), undefined);
});
