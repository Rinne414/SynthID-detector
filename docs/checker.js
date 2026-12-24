// Runs checks on a pool of workers: quick searches first, then the wide search of the
// pictures in which nothing was found, in small parts so that new pictures get in between.

import { refinements, wideSearch } from './search.js';

// The smallest module with one 128-bit instruction.
const SIMD_PROBE = new Uint8Array([
  0, 97, 115, 109, 1, 0, 0, 0, 1, 5, 1, 96, 0, 1, 123, 3, 2, 1, 0, 10, 10, 1, 8, 0, 65, 0, 253,
  15, 253, 98, 11,
]);
const PART = 36; // hypotheses per job, roughly half a second

async function loadFiles() {
  const get = async (name) => {
    const response = await fetch(name);
    if (!response.ok) throw new Error(`${name}: ${response.status}`);
    return response;
  };
  const [info, packed, kernel] = await Promise.all([
    get('patterns.json').then((r) => r.json()),
    get('patterns.bin').then((r) => r.blob()),
    get('kernel.wasm').then((r) => r.arrayBuffer()),
  ]);
  const unpacked = packed.stream().pipeThrough(new DecompressionStream('gzip'));
  const patterns = new Int8Array(await new Response(unpacked).arrayBuffer());
  return { info, patterns, module: await WebAssembly.compile(kernel) };
}

/** Safari has all of these since version 16.4, the others for longer. */
export function browserCanRunIt() {
  return [self.OffscreenCanvas, self.DecompressionStream, self.createImageBitmap].every(Boolean)
    && WebAssembly.validate(SIMD_PROBE);
}

function threadCount() {
  return Math.max(1, Math.min(12, Math.floor((navigator.hardwareConcurrency || 4) / 2)));
}

export class Checker {
  constructor() {
    this.urgent = [];
    this.later = [];
    this.waiting = new Map();
    this.jobs = 0;
    this.turn = Promise.resolve();
    this.ready = this.start();
  }

  async start() {
    const { info, patterns, module } = await loadFiles();
    this.info = info;
    this.limits = info.thresholds;
    this.names = info.patterns.map((p) => p.name);
    this.wideNames = info.patterns.filter((p) => p.wide).map((p) => p.name);
    this.workers = await Promise.all(Array.from({ length: threadCount() }, async () => {
      const worker = { thread: new Worker('worker.js', { type: 'module' }), image: null };
      worker.thread.onmessage = ({ data }) => this.finish(worker, data);
      worker.thread.onerror = (event) => this.crash(worker, event);
      await this.send(worker, { type: 'init', module, patterns, names: this.names, info });
      return worker;
    }));
    this.idle = [...this.workers];
  }

  send(worker, message) {
    const job = ++this.jobs;
    return new Promise((resolve, reject) => {
      this.waiting.set(job, { worker, resolve, reject });
      worker.thread.postMessage({ ...message, job });
    });
  }

  finish(worker, { job, result, error }) {
    const { resolve, reject } = this.waiting.get(job);
    this.waiting.delete(job);
    if (error) reject(new Error(error));
    else resolve(result);
    if (this.idle) {
      this.idle.push(worker);
      this.next();
    }
  }

  crash(worker, event) {
    for (const [job, entry] of this.waiting) {
      if (entry.worker !== worker) continue;
      this.waiting.delete(job);
      entry.reject(new Error(event.message || 'worker stopped'));
    }
  }

  /** `task(worker)` returns the message to send, or null when it is no longer wanted. */
  queue(list, task) {
    return new Promise((resolve, reject) => {
      list.push({ task, resolve, reject });
      this.next();
    });
  }

  next() {
    while (this.idle?.length && (this.urgent.length || this.later.length)) {
      const { task, resolve, reject } = this.urgent.shift() || this.later.shift();
      const worker = this.idle[this.idle.length - 1];
      const message = task(worker);
      if (!message) {
        resolve(null);
        continue;
      }
      this.idle.pop();
      this.send(worker, message).then(resolve, reject);
    }
  }

  /**
   * Checks one picture. `report(state)` is called with every change; state.stage is
   * 'quick', 'queued' or 'wide' (with progress 0-1). `signal` stops the wide search,
   * `unwanted()` tells that the picture was taken off the list; the result is then null.
   */
  async check(file, { wide, signal, report, unwanted = () => false }) {
    await this.ready;
    const first = await this.queue(this.urgent, (worker) => {
      if (unwanted()) return null;
      worker.image = null;
      report({ stage: 'quick' });
      return { type: 'quick', file };
    });
    if (!first) return null;
    const { width, height } = first;
    if (first.unreadable) return { unreadable: true };
    if (first.tooSmall) return { width, height, tooSmall: true };
    const whole = strongest(first.whole, this.limits.whole);
    const base = { width, height, patch: whole.patch };
    if (whole.z >= whole.limit) return { ...base, ...whole, how: 'whole' };
    const native = strongest(first.native, this.limits.native);
    if (native?.z >= native?.limit) return { ...base, ...native, how: 'native' };
    const miss = { ...base, name: null, z: whole.z, limit: whole.limit };
    if (!wide) return { ...miss, skipped: true };

    report({ stage: 'queued', ...base });
    const turn = this.turn;
    let done;
    this.turn = new Promise((resolve) => { done = resolve; });
    try {
      await turn; // one wide search at a time, each on all workers
      if (signal.aborted) return { ...miss, skipped: true };
      const found = await this.searchWide(file, signal, (progress) =>
        report({ stage: 'wide', progress, ...base }));
      return found ? { ...base, ...found, how: 'wide' } : { ...miss, stopped: signal.aborted };
    } finally {
      done();
    }
  }

  async searchWide(file, signal, progress) {
    const id = ++this.jobs;
    const { maps, size } = await this.queue(this.later, (worker) => {
      worker.image = id;
      return { type: 'maps', id, file };
    });
    const image = { id, maps, size };
    const found = await this.scan(image, signal, progress);
    return found && { ...found, patch: await this.picture(image, found) };
  }

  /** Message for a job on an image; the maps go along when the worker holds another one. */
  about(worker, image, message) {
    const maps = worker.image === image.id ? null : image.maps;
    worker.image = image.id;
    return { ...message, id: image.id, size: image.size, maps };
  }

  async picture(image, { name, original }) {
    const { patch } = await this.queue(this.urgent, (worker) =>
      this.about(worker, image, { type: 'patch', original, name }));
    return patch;
  }

  /** Best {name, z, original} at or above the limit, or null. */
  async scan(image, signal, progress) {
    const originals = spread(wideSearch(this.info.search, ...image.size));
    const seen = [];
    let found = null, done = 0, failed = false;
    const run = async (part, names) => {
      const result = await this.queue(this.later, (worker) =>
        found || failed || signal.aborted ? null : this.about(worker, image, { type: 'scan', originals: part, names }));
      if (!result || failed) return;
      for (const [name, z] of Object.entries(result.z)) {
        z.forEach((value, i) => {
          const hit = { name, z: value, limit: this.limits.wide[name], original: part[i] };
          seen.push(hit);
          if (value >= hit.limit && (!found || value > found.z)) found = hit;
        });
      }
      done += part.length;
      progress(Math.min(1, done / (originals.length * 1.04)));
    };
    const all = (jobs) => Promise.all(jobs).catch((error) => {
      failed = true; // the other parts must not go on
      throw error;
    });
    await all(parts(originals).map((part) => run(part, this.wideNames)));
    if (found || signal.aborted) return found;
    const { refine_from: from, refine_count: count } = this.info.search;
    const best = seen.filter((s) => s.z >= from).sort((a, b) => b.z - a.z).slice(0, count);
    await all(best.map((s) => run(refinements(this.info.search, s.original), [s.name])));
    return found;
  }
}

/** The pattern that is furthest above, or least below, its threshold. */
function strongest(results, limits) {
  const list = Object.entries(results).map(([name, r]) => ({ name, limit: limits[name], ...r }));
  return list.sort((a, b) => (b.z - b.limit) - (a.z - a.limit))[0] || null;
}

/** Groups of equal height stay together, and the groups are visited in a scattered order. */
function spread(originals) {
  const groups = new Map();
  for (const o of originals) groups.set(o[0], [...(groups.get(o[0]) || []), o]);
  const list = [...groups.values()];
  const step = 37;
  return Array.from({ length: step }, (_, k) => list.filter((_, i) => i % step === k)).flat(2);
}

function parts(originals) {
  const out = [];
  for (const o of originals) {
    const last = out[out.length - 1];
    if (last && (last.length < PART || last[last.length - 1][0] === o[0])) last.push(o);
    else out.push([o]);
  }
  return out;
}
