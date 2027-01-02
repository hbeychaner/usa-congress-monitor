import assert from 'node:assert/strict';
import test from 'node:test';

import { currentCongress } from '../src/shared/congress.ts';

test('a Congress begins on January 3 of an odd year', () => {
  const on = day => currentCongress(new Date(`${day}T12:00:00Z`));
  assert.equal(on('2027-01-02'), 119);
  assert.equal(on('2027-01-03'), 120);
  assert.equal(on('2026-01-01'), 119);
  assert.equal(on('2028-12-31'), 120);
});
