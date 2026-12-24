// Runs the page's own modules in Node on the pictures test_web.py wrote and prints JSON.
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import zlib from 'node:zlib';

const [folder, docs] = process.argv.slice(2);
const load = (name) => import(pathToFileURL(path.join(docs, name)));
const { Engine } = await load('engine.js');
const { contentBox, cutMaps, readPlanes, scoreMaps } = await load('score.js');
const { nativeCrops, wideSearch } = await load('search.js');
const { STRINGS } = await load('strings.js');

const info = JSON.parse(fs.readFileSync(path.join(docs, 'patterns.json')));
const unpacked = zlib.gunzipSync(fs.readFileSync(path.join(docs, info.file)));
const all = new Int8Array(unpacked.buffer, unpacked.byteOffset, unpacked.length);
const size = all.length / info.patterns.length;
const engine = new Engine(
  new WebAssembly.Module(fs.readFileSync(path.join(docs, 'kernel.wasm'))),
  Object.fromEntries(info.patterns.map((p, i) => [p.name, all.subarray(i * size, (i + 1) * size)])),
);
const wideNames = info.patterns.filter((p) => p.wide).map((p) => p.name);

const pictures = JSON.parse(fs.readFileSync(path.join(folder, 'pictures.json')));
const results = pictures.map(({ file, height, width, every }) => {
  const rgba = fs.readFileSync(path.join(folder, file));
  const planes = readPlanes((a, b) => rgba.subarray(a * width * 4, b * width * 4), height, width);
  const maps = scoreMaps(planes);
  const shape = [planes.h, planes.w];
  const box = contentBox(planes);
  const whole = {};
  const keep = (found) => {
    for (const [name, { z }] of Object.entries(found)) whole[name] = Math.max(whole[name] ?? -9, z);
  };
  if (box) {
    engine.load(cutMaps(maps, box));
    keep(engine.whole(box[1] - box[0], box[3] - box[2], 33));
  }
  engine.load(maps);
  keep(engine.whole(...shape, 33));
  const crops = nativeCrops(info.search, height, width);
  const wide = wideSearch(info.search, ...shape);
  return {
    box,
    whole,
    native: engine.peaks(shape, crops.map(([h, w]) => [h * shape[0] / height, w * shape[1] / width]), engine.names),
    wideCount: wide.length,
    wide: engine.peaks(shape, wide.filter((_, i) => i % every === 0), wideNames),
  };
});
const texts = Object.fromEntries(Object.entries(STRINGS).map(([k, v]) => [k, v]));
console.log(JSON.stringify({ results, texts }));
