import test from 'node:test';
import assert from 'node:assert/strict';
import { languages, strings } from '../src/strings.js';

const shape = (o) => Object.entries(o).map(([k, v]) => [k, typeof v, typeof v === 'object' ? shape(v) : typeof v === 'function' ? v.length : 0]);

test('both languages have the same texts', () => assert.deepEqual(shape(languages.de), shape(languages.en)));
test('falls back to English', () => {
  assert.equal(strings('de-CH'), languages.de);
  assert.equal(strings('fr'), languages.en);
});
