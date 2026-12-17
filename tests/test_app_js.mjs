import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const app = require('../app.js');

test('parseSortableNumber handles K/M/B/T currency suffixes and data-sort-value', () => {
  assert.equal(app.parseSortableNumber('$860.0M'), 860_000_000);
  assert.equal(app.parseSortableNumber('$2.95B'), 2_950_000_000);
  assert.equal(app.parseSortableNumber('$500K'), 500_000);
  assert.equal(app.parseSortableNumber('$1.25T'), 1_250_000_000_000);
  assert.equal(app.parseSortableNumber('$2.95B', '2950000000'), 2_950_000_000);
  assert.ok(Number.isNaN(app.parseSortableNumber('—')));
  assert.ok(Number.isNaN(app.parseSortableNumber('Missing population data')));
});

test('compareSortValues orders $860.0M below $2.95B', () => {
  const values = ['$860.0M', '$2.95B', '$500K', '$1.10B', '—'];
  const asc = [...values].sort((a, b) => app.compareSortValues(a, b, undefined, undefined, 1));
  assert.deepEqual(asc, ['$500K', '$860.0M', '$1.10B', '$2.95B', '—']);

  const desc = [...values].sort((a, b) => app.compareSortValues(a, b, undefined, undefined, -1));
  assert.deepEqual(desc, ['$2.95B', '$1.10B', '$860.0M', '$500K', '—']);
});

test('escapeHtml neutralizes HTML and attribute injection payloads', () => {
  const payload = `<img src="x" onerror='alert("xss")'> & <script>evil()</script>`;
  const escaped = app.escapeHtml(payload);
  assert.equal(
    escaped,
    '&lt;img src=&quot;x&quot; onerror=&#39;alert(&quot;xss&quot;)&#39;&gt; &amp; &lt;script&gt;evil()&lt;/script&gt;'
  );
  assert.ok(!escaped.includes('<script>'));
});

test('sumNullable returns null when all values are null and sums finite numbers', () => {
  assert.equal(app.sumNullable([{ disbursed_usd: null }, { disbursed_usd: undefined }], 'disbursed_usd'), null);
  assert.equal(app.sumNullable([{ disbursed_usd: 10 }, { disbursed_usd: null }, { disbursed_usd: 25 }], 'disbursed_usd'), 35);
});

test('isValidCoordPair rejects out-of-range coordinates like years', () => {
  assert.equal(app.isValidCoordPair(-6.2, 106.8), true);
  assert.equal(app.isValidCoordPair(2024, null), false);
  assert.equal(app.isValidCoordPair(91, 106.8), false);
  assert.equal(app.isValidCoordPair(-6.2, 181), false);
});

test('app.js does not fabricate FDI coordinates and index.html includes SRI on CDN assets', () => {
  const repoRoot = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
  const appSource = fs.readFileSync(path.join(repoRoot, 'app.js'), 'utf-8');
  const htmlSource = fs.readFileSync(path.join(repoRoot, 'index.html'), 'utf-8');

  assert.ok(!appSource.includes('FDI_ZONES'), 'FDI_ZONES synthetic coordinate lookup must not exist');
  assert.ok(!appSource.includes('assignFDICoords'), 'assignFDICoords fabrication helper must not exist');
  assert.ok(!appSource.includes('Math.random('), 'Math.random() jitter must not exist');

  const cdnMatches = htmlSource.match(/https:\/\/(unpkg\.com|cdn\.plot\.ly)\/[^"']+/g) || [];
  assert.equal(cdnMatches.length, 3);
  assert.equal((htmlSource.match(/integrity="sha384-[A-Za-z0-9+/=]+"/g) || []).length, 3);
  assert.equal((htmlSource.match(/crossorigin="anonymous"/g) || []).length, 3);
});
