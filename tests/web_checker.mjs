// The page's scheduler with stand-in workers: what happens when a job fails or is dropped.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const docs = process.argv[2];
const quickJobs = [];
let failScan = false;

globalThis.fetch = async (name) => new Response(fs.readFileSync(path.join(docs, name)));
Object.defineProperty(globalThis, 'navigator', { value: { hardwareConcurrency: 4 } });
globalThis.Worker = class {
  postMessage({ job, type, file, originals, names }) {
    const weak = { google: { z: 1, patch: [] }, openai: { z: 1, patch: [] } };
    if (type === 'quick') quickJobs.push(file);
    const result = {
      init: () => ({}),
      quick: () => ({ width: 800, height: 600, whole: weak, native: {} }),
      maps: () => ({ maps: [], size: [600, 800] }),
      scan: () => ({ z: Object.fromEntries(names.map((n) => [n, originals.map(() => 1)])) }),
    }[type];
    const error = failScan && type === 'scan' ? 'broken on purpose' : undefined;
    failScan = failScan && !error;
    setTimeout(() => this.onmessage({ data: { job, error, result: error ? undefined : result() } }), 1);
  }
};

const { Checker } = await import(pathToFileURL(path.join(docs, 'checker.js')));
const checker = new Checker();
const options = (extra) => ({ wide: true, signal: new AbortController().signal, report() {}, ...extra });

const plain = await checker.check('plain', options());
assert.equal(plain.name, null);
assert.ok(!plain.stopped && !plain.skipped);

failScan = true;
let reports = 0;
await assert.rejects(checker.check('fails', options({ report: () => { reports += 1; } })), /on purpose/);
const before = reports;
await new Promise((resolve) => { setTimeout(resolve, 200); });
assert.equal(reports, before, 'a failed picture must not report progress again');
assert.equal((await checker.check('next', options())).name, null);

quickJobs.length = 0;
const dropped = Array.from({ length: 50 }, (_, i) => checker.check(`old ${i}`, options({ unwanted: () => true })));
await checker.check('new', options());
assert.deepEqual(quickJobs, ['new'], 'pictures taken off the list must not be checked');
assert.ok((await Promise.all(dropped)).every((r) => r === null));
console.log('ok');
process.exit(0);
