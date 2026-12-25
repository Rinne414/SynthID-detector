// Runs the watermark check of s-gehring/ai-watermark-addon (MIT) for tools/compare_other.py.
//   node tools/addon_worker.mjs PATH-OF-ITS-REPOSITORY
// stdin: for every picture 8 bytes (width, height, little endian) and its RGB pixels.
// stdout: one JSON line per picture. Nothing of the add-on is part of this repository.
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const background = resolve(process.argv[2], 'src/background');
const { detectSynthId, searchCroppedSynthId } = await import(pathToFileURL(resolve(background, 'synthid.ts')));
const config = JSON.parse(readFileSync(resolve(process.argv[2], 'synthid.json'), 'utf8'));
const detectors = config.templates.map((entry) => {
  const bytes = new Uint8Array(readFileSync(resolve(background, 'synthid-templates', entry.file)));
  return { ...entry, weights: bytes.subarray(0, bytes.length / 2), phases: bytes.subarray(bytes.length / 2) };
});

function check(image) {
  const spectra = new Map();
  const whole = detectSynthId(image, detectors, spectra);
  if (whole) return { found: whole, pattern: 'whole' };
  const crop = searchCroppedSynthId(image, detectors, config.cropSearch, spectra);
  return crop ? { found: crop, pattern: 'crop' } : { found: '', pattern: '' };
}

let waiting = Buffer.alloc(0);
for await (const chunk of process.stdin) {
  waiting = Buffer.concat([waiting, chunk]);
  while (waiting.length >= 8) {
    const width = waiting.readUInt32LE(0);
    const height = waiting.readUInt32LE(4);
    const end = 8 + width * height * 3;
    if (waiting.length < end) break;
    const image = { width, height, channels: 3, data: waiting.subarray(8, end) };
    process.stdout.write(JSON.stringify(check(image)) + '\n');
    waiting = waiting.subarray(end);
  }
}
