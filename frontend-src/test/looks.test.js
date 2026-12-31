import test from 'node:test';
import assert from 'node:assert/strict';
import { dashboards, findLook, lookOf } from '../src/looks.js';

const card = (style) => ({ type: 'custom:raum-dashboard-card', ...(style && { style }) });
const views = (...cards) => ({ views: [{ cards: [{ type: 'markdown' }] }, { sections: [{ cards }] }] });

test('finds the style of the Nordlicht card, however deep it is', () => {
  assert.equal(lookOf(views(card('bunt'))), 'pop');
  assert.equal(lookOf({ views: [{ cards: [card('ruhig')] }] }), 'calm');
  // Before Nordlicht had styles.
  assert.equal(lookOf(views(card())), 'classic');
  // A style that does not exist yet.
  assert.equal(lookOf(views(card('neon'))), 'calm');
  assert.equal(lookOf(views({ type: 'entities', style: 'bunt' })), null);
  assert.equal(lookOf(null), null);
});

const panels = Object.fromEntries(['a', 'lovelace', 'b'].map((path) => [path, { component_name: 'lovelace', url_path: path }]));
panels.map = { component_name: 'map', url_path: 'map' };

test('the start dashboard comes first', async () => {
  assert.deepEqual(dashboards({ panels }), ['lovelace', 'a', 'b']);
  assert.deepEqual(dashboards({ panels }, 'b'), ['b', 'lovelace', 'a']);
  assert.deepEqual(dashboards({ panels, systemData: { default_panel: 'a' } }, 'b'), ['a', 'lovelace', 'b']);
  const configs = { a: views(card('bunt')), b: views(card('ruhig')) };
  const connection = { sendMessagePromise: async ({ url_path: path }) => configs[path] ?? Promise.reject(new Error('config_not_found')) };
  assert.equal(await findLook({ panels, connection }), 'pop');
  assert.equal(await findLook({ panels, connection, userData: { default_panel: 'b' } }), 'calm');
  assert.equal(await findLook({ panels: {}, connection }), null);
});
