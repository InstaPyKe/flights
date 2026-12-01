import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';

const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Z]:)/, '$1')), '..');
const PUBLIC_DIR = path.join(ROOT, 'public');
const DATA_DIR = path.join(PUBLIC_DIR, 'data');

test('All 6 static JSON files exist and conform to schema keys', () => {
  const expectedFiles = {
    'competitions.json': ['schemaVersion', 'generatedAtUtc', 'count', 'competitions'],
    'fixtures.json': ['schemaVersion', 'generatedAtUtc', 'count', 'fixtures'],
    'live.json': ['schemaVersion', 'generatedAtUtc', 'liveCoverageAvailable', 'status', 'notice', 'count', 'matches'],
    'results.json': ['schemaVersion', 'generatedAtUtc', 'count', 'preservedHistoricalCount', 'results'],
    'predictions.json': ['schemaVersion', 'generatedAtUtc', 'modelName', 'modelVersion', 'disclaimer', 'backtest', 'count', 'predictions'],
    'metadata.json': ['schemaVersion', 'version', 'contentHash', 'generatedAtUtc', 'lastSuccessfulUpdateUtc', 'sourceName', 'sourceUrl', 'sourceLicense', 'datasetCoverage', 'dataFreshness', 'lastSyncStatus', 'liveData', 'files'],
  };

  for (const [filename, keys] of Object.entries(expectedFiles)) {
    const filePath = path.join(DATA_DIR, filename);
    assert.ok(fs.existsSync(filePath), `Missing ${filename}`);
    const parsed = JSON.parse(fs.readFileSync(filePath, 'utf8'));
    for (const k of keys) {
      assert.ok(k in parsed, `${filename} missing required key: ${k}`);
    }
  }
});

test('Cloudflare Pages _headers configures JSON content-type and cache rules', () => {
  const headers = fs.readFileSync(path.join(PUBLIC_DIR, '_headers'), 'utf8');
  assert.match(headers, /\/data\/\*\.json/);
  assert.match(headers, /application\/json/);
  assert.match(headers, /Cache-Control/);
});

test('Single self-contained index.html includes inline CSS, valid inline JS, and all 9 sections', () => {
  const html = fs.readFileSync(path.join(PUBLIC_DIR, 'index.html'), 'utf8');
  assert.ok(html.includes('<style>'), 'Expected inline CSS <style>');
  assert.ok(html.includes('<script>'), 'Expected inline JS <script>');
  assert.ok(!html.includes('/assets/css/styles.css'), 'Should be self-contained without external styles.css');
  assert.ok(!html.includes('/assets/js/app.js'), 'Should be self-contained without external app.js');

  const requiredIds = [
    'id="home"',
    'id="todays-matches"',
    'id="upcoming-fixtures"',
    'id="results"',
    'id="ai-predictions"',
    'id="jackpot-analysis"',
    'id="about"',
    'id="download-android"',
    'id="download-ios"',
  ];
  for (const idAttr of requiredIds) {
    assert.ok(html.includes(idAttr), `index.html missing section ${idAttr}`);
  }

  // Extract inline <script> and validate JavaScript syntax
  const scriptMatch = html.match(/<script>([\s\S]*?)<\/script>/);
  assert.ok(scriptMatch && scriptMatch[1], 'Inline script block not found');
  assert.doesNotThrow(() => new Function(scriptMatch[1]), 'Inline JS has syntax error');
});
