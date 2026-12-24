// One of several workers. Decodes a picture, runs the two quick searches and, on request,
// parts of the wide search. Nothing here sends data anywhere.

import { Engine } from './engine.js';
import { MIN_SIDE, contentBox, cutMaps, readPlanes, scoreMaps } from './score.js';
import { nativeCrops } from './search.js';

const PATCH = 33; // side of the match picture, in frame pixels
const STAGES = { init, quick, maps, scan, patch };

let engine = null;
let info = null;
let loaded = null; // id of the image whose maps the engine holds

function init({ module, patterns, names, info: given }) {
  const size = patterns.length / names.length;
  engine = new Engine(module, Object.fromEntries(
    names.map((name, i) => [name, patterns.subarray(i * size, (i + 1) * size)])));
  info = given;
  return {};
}

async function decode(file) {
  let bitmap;
  try {
    bitmap = await createImageBitmap(file, {
      colorSpaceConversion: 'none',
      premultiplyAlpha: 'none',
    });
  } catch {
    return { unreadable: true };
  }
  const { width, height } = bitmap;
  if (Math.min(width, height) < MIN_SIDE) {
    bitmap.close();
    return { width, height, planes: null };
  }
  let canvas = null, context = null;
  const readRows = (from, to) => {
    if (!canvas || canvas.height !== to - from) {
      canvas = new OffscreenCanvas(width, to - from);
      context = canvas.getContext('2d', { willReadFrequently: true });
    }
    context.fillStyle = '#fff'; // transparent parts count as white
    context.fillRect(0, 0, width, to - from);
    context.drawImage(bitmap, 0, -from);
    return context.getImageData(0, 0, width, to - from).data;
  };
  const planes = readPlanes(readRows, height, width);
  bitmap.close();
  return { width, height, planes };
}

/** Whole picture and native-size crops. */
async function quick({ file }) {
  const { unreadable, width, height, planes } = await decode(file);
  if (unreadable) return { unreadable };
  if (!planes) return { width, height, tooSmall: true };
  const maps = scoreMaps(planes);
  const size = [planes.h, planes.w];
  const box = contentBox(planes);
  const whole = {};
  const keepBest = (found) => {
    for (const [name, result] of Object.entries(found)) {
      if (!whole[name] || result.z > whole[name].z) whole[name] = result;
    }
  };
  if (box) {
    engine.load(cutMaps(maps, box));
    keepBest(engine.whole(box[1] - box[0], box[3] - box[2], PATCH));
  }
  engine.load(maps);
  loaded = null;
  keepBest(engine.whole(...size, PATCH));

  const originals = nativeCrops(info.search, height, width)
    .map(([h, w]) => [(h * size[0]) / height, (w * size[1]) / width]);
  const native = {};
  for (const [name, z] of Object.entries(engine.peaks(size, originals, engine.names))) {
    if (!z.length) continue;
    const top = z.indexOf(Math.max(...z));
    native[name] = { z: z[top] };
    if (z[top] >= info.thresholds.native[name]) {
      native[name].patch = engine.patch(size, originals[top], name, PATCH);
    }
  }
  return { width, height, whole, native };
}

/** Score maps for the wide search, which several workers share. */
async function maps({ id, file }) {
  const { planes } = await decode(file);
  const result = scoreMaps(planes);
  engine.load(result);
  loaded = id;
  return { maps: result, size: [planes.h, planes.w] };
}

function use(id, given) {
  if (given) {
    engine.load(given);
    loaded = id;
  }
  if (loaded !== id) throw new Error('image is not loaded');
}

function scan({ id, maps: given, size, originals, names }) {
  use(id, given);
  return { z: engine.peaks(size, originals, names) };
}

function patch({ id, maps: given, size, original, name }) {
  use(id, given);
  return { patch: engine.patch(size, original, name, PATCH) };
}

self.onmessage = async ({ data }) => {
  try {
    self.postMessage({ job: data.job, result: await STAGES[data.type](data) });
  } catch (error) {
    self.postMessage({ job: data.job, error: String(error?.message || error) });
  }
};
