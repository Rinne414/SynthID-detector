// Turns an image into a score map in which a faint added pattern stands out.
// Same arithmetic as pattern_detector/score.py, where each step is explained.

export const MIN_SIDE = 128;
const MAX_PIXELS = 2100000;
const BLOCK_SHIFTS = [[0, 0], [2, 6], [4, 4], [6, 2]];
const DEAD_ZONE = 1.501;
const SCALE_FLOOR = 0.5;
const SCALE_SELF = 0.3;
const SCALE_MIN = 0.05;
const ENERGY_CAP = 3;
const EDGE_SPREAD = 12;
const EDGE_MIN = 20;
const MIN_CONTENT = 0.2;

const DCT = new Float64Array(64);
for (let u = 0; u < 8; u++) {
  for (let x = 0; x < 8; x++) {
    DCT[u * 8 + x] = (u ? 0.5 : Math.sqrt(1 / 8)) * Math.cos(((2 * x + 1) * u * Math.PI) / 16);
  }
}

export function reducedSize(h, w) {
  const f = Math.sqrt(MAX_PIXELS / (h * w));
  return f >= 1 ? [h, w] : [Math.floor(h * f + 0.5), Math.floor(w * f + 0.5)];
}

/** Antialiased triangle filter from `size` samples to `out` samples. */
function shrinkTaps(size, out) {
  const scale = out / size;
  const reach = 1 / scale;
  const taps = [];
  for (let i = 0; i < out; i++) {
    const centre = (i + 0.5) / scale - 0.5;
    const first = Math.max(0, Math.floor(centre - reach) + 1);
    const last = Math.min(size - 1, Math.ceil(centre + reach) - 1);
    const weights = [];
    let sum = 0;
    for (let j = first; j <= last; j++) {
      const v = Math.max(0, 1 - Math.abs(j - centre) / reach);
      weights.push(v);
      sum += v;
    }
    taps.push({ first, weights: Float64Array.from(weights, (v) => v / sum) });
  }
  return taps;
}

/**
 * Reads the picture strip by strip into [luma, cb, cr] at the reduced size, so that a
 * large photo never has to be held as floating-point numbers.
 * readRows(from, to) returns the RGBA bytes of those rows.
 */
export function readPlanes(readRows, height, width) {
  const [hh, ww] = reducedSize(height, width);
  const same = hh === height && ww === width;
  const down = same ? null : shrinkTaps(height, hh);
  const across = same ? null : shrinkTaps(width, ww);
  const planes = [0, 1, 2].map(() => new Float32Array(hh * ww));
  const line = new Float32Array(ww * 3);
  let firstTarget = 0;
  for (let from = 0; from < height; from += STRIP) {
    const to = Math.min(height, from + STRIP);
    const rgba = readRows(from, to);
    for (let y = from; y < to; y++) {
      reduceLine(rgba, (y - from) * width * 4, across, ww, line);
      if (same) {
        addLine(planes, y * ww, line, ww, 1);
        continue;
      }
      while (firstTarget < hh && lastRow(down[firstTarget]) < y) firstTarget++;
      for (let t = firstTarget; t < hh && down[t].first <= y; t++) {
        addLine(planes, t * ww, line, ww, down[t].weights[y - down[t].first]);
      }
    }
  }
  return { planes, h: hh, w: ww };
}

const STRIP = 256;
const lastRow = ({ first, weights }) => first + weights.length - 1;

function reduceLine(rgba, at, across, ww, line) {
  for (let x = 0; x < ww; x++) {
    let r = 0, g = 0, b = 0;
    if (across) {
      const { first, weights } = across[x];
      for (let k = 0, p = at + first * 4; k < weights.length; k++, p += 4) {
        const v = weights[k];
        r += v * rgba[p];
        g += v * rgba[p + 1];
        b += v * rgba[p + 2];
      }
    } else {
      const p = at + x * 4;
      r = rgba[p];
      g = rgba[p + 1];
      b = rgba[p + 2];
    }
    line[x * 3] = 0.299 * r + 0.587 * g + 0.114 * b;
    line[x * 3 + 1] = -0.168736 * r - 0.331264 * g + 0.5 * b;
    line[x * 3 + 2] = 0.5 * r - 0.418688 * g - 0.081312 * b;
  }
}

function addLine(planes, at, line, ww, weight) {
  const [y, cb, cr] = planes;
  for (let x = 0; x < ww; x++) {
    y[at + x] += weight * line[x * 3];
    cb[at + x] += weight * line[x * 3 + 1];
    cr[at + x] += weight * line[x * 3 + 2];
  }
}

const tmp = new Float64Array(64);

/** out = A * b * At for the 8x8 block at `at`; `inverse` uses the transposed matrix. */
function transformBlock(a, at, stride, inverse) {
  for (let y = 0; y < 8; y++) {
    const p = at + y * stride;
    const v0 = a[p], v1 = a[p + 1], v2 = a[p + 2], v3 = a[p + 3];
    const v4 = a[p + 4], v5 = a[p + 5], v6 = a[p + 6], v7 = a[p + 7];
    for (let u = 0; u < 8; u++) {
      const d = inverse ? u : u * 8;
      const s = inverse ? 8 : 1;
      tmp[y * 8 + u] =
        v0 * DCT[d] + v1 * DCT[d + s] + v2 * DCT[d + 2 * s] + v3 * DCT[d + 3 * s] +
        v4 * DCT[d + 4 * s] + v5 * DCT[d + 5 * s] + v6 * DCT[d + 6 * s] + v7 * DCT[d + 7 * s];
    }
  }
  for (let x = 0; x < 8; x++) {
    const v0 = tmp[x], v1 = tmp[x + 8], v2 = tmp[x + 16], v3 = tmp[x + 24];
    const v4 = tmp[x + 32], v5 = tmp[x + 40], v6 = tmp[x + 48], v7 = tmp[x + 56];
    for (let u = 0; u < 8; u++) {
      const d = inverse ? u : u * 8;
      const s = inverse ? 8 : 1;
      a[at + u * stride + x] =
        v0 * DCT[d] + v1 * DCT[d + s] + v2 * DCT[d + 2 * s] + v3 * DCT[d + 3 * s] +
        v4 * DCT[d + 4 * s] + v5 * DCT[d + 5 * s] + v6 * DCT[d + 6 * s] + v7 * DCT[d + 7 * s];
    }
  }
}

function forEachBlock(h, w, visit) {
  for (let y = 0, k = 0; y < h; y += 8) {
    for (let x = 0; x < w; x += 8, k++) visit(y * w + x, k);
  }
}

/** 3x3 mean over blocks that ignores positions outside the image. */
function smooth3(a, rows, cols) {
  const out = new Float64Array(a.length);
  for (let y = 0; y < rows; y++) {
    for (let x = 0; x < cols; x++) {
      let sum = 0, count = 0;
      for (let j = Math.max(0, y - 1); j <= Math.min(rows - 1, y + 1); j++) {
        for (let i = Math.max(0, x - 1); i <= Math.min(cols - 1, x + 1); i++) {
          sum += a[j * cols + i];
          count++;
        }
      }
      out[y * cols + x] = sum / count;
    }
  }
  return out;
}

/** Replaces the plane's 8x8 DCT coefficients by their scores and transforms back. */
function scoreGrid(plane, h, w) {
  const rows = h / 8, cols = w / 8, blocks = rows * cols;
  const typical = new Float64Array(64);
  forEachBlock(h, w, (at) => {
    transformBlock(plane, at, w, false);
    for (let i = 0; i < 64; i++) typical[i] += Math.abs(plane[at + (i >> 3) * w + (i & 7)]);
  });
  for (let i = 0; i < 64; i++) typical[i] = typical[i] / blocks + SCALE_MIN;

  const relative = new Float64Array(blocks);
  forEachBlock(h, w, (at, k) => {
    let sum = 0;
    for (let i = 1; i < 64; i++) sum += Math.abs(plane[at + (i >> 3) * w + (i & 7)]) / typical[i];
    relative[k] = sum / 64;
  });
  const activity = smooth3(relative, rows, cols);

  const energy = new Float64Array(blocks);
  let total = 0;
  forEachBlock(h, w, (at, k) => {
    let sum = 0;
    plane[at] = 0;
    for (let i = 1; i < 64; i++) {
      const p = at + (i >> 3) * w + (i & 7);
      const c = plane[p];
      const size = Math.abs(c);
      const s = size > DEAD_ZONE
        ? Math.sign(c) / (typical[i] * activity[k] + SCALE_FLOOR + SCALE_SELF * size)
        : 0;
      plane[p] = s;
      sum += s * s;
    }
    energy[k] = Math.sqrt(sum);
    total += energy[k];
  });
  const limit = (total / blocks) * ENERGY_CAP;
  forEachBlock(h, w, (at, k) => {
    const gain = Math.min(1, limit / (energy[k] + 1e-6));
    if (gain < 1) {
      for (let i = 0; i < 64; i++) plane[at + (i >> 3) * w + (i & 7)] *= gain;
    }
    transformBlock(plane, at, w, true);
  });
}

function shifted(a, h, w, dy, dx) {
  const out = new Float32Array(a.length);
  for (let y = 0; y < h; y++) {
    const from = ((y + dy + h) % h) * w;
    for (let x = 0; x < w; x++) out[y * w + x] = a[from + ((x + dx + w) % w)];
  }
  return out;
}

function scorePlane(plane, h, w, step) {
  const total = new Float32Array(plane.length);
  for (const [dy, dx] of BLOCK_SHIFTS) {
    const part = shifted(plane, h, w, dy / step, dx / step);
    scoreGrid(part, h, w);
    const back = shifted(part, h, w, -dy / step, -dx / step);
    for (let i = 0; i < total.length; i++) total[i] += back[i] / BLOCK_SHIFTS.length;
  }
  return { data: total, h, w };
}

/** [luma, cb, cr] score maps of the planes; chroma has half the size. */
export function scoreMaps({ planes, h: fullH, w: fullW }) {
  const h = Math.floor(fullH / 16) * 16, w = Math.floor(fullW / 16) * 16;
  const luma = new Float32Array(h * w);
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) luma[y * w + x] = planes[0][y * fullW + x] - 128;
  }
  const maps = [scorePlane(luma, h, w, 1)];
  for (const p of planes.slice(1)) {
    const half = new Float32Array((h * w) / 4);
    for (let y = 0; y < h / 2; y++) {
      for (let x = 0; x < w / 2; x++) {
        const i = 2 * y * fullW + 2 * x;
        half[(y * w) / 2 + x] = (p[i] + p[i + 1] + p[i + fullW] + p[i + fullW + 1]) / 4;
      }
    }
    maps.push(scorePlane(half, h / 2, w / 2, 2));
  }
  return maps;
}

/** [top, bottom, left, right] inside plain borders, or null when there are none. */
export function contentBox({ planes, h, w }) {
  const isBusy = (start, step, count) => planes.some((p) => {
    let low = Infinity, high = -Infinity;
    for (let i = 0, at = start; i < count; i++, at += step) {
      if (p[at] < low) low = p[at];
      if (p[at] > high) high = p[at];
    }
    return high - low > EDGE_SPREAD;
  });
  const ends = (count, busy) => {
    let from = 0, to = count - 1;
    while (from < count && !busy(from)) from++;
    if (from === count) return [0, 0];
    while (!busy(to)) to--;
    return [Math.floor(from / 2) * 2, Math.floor((to + 2) / 2) * 2];
  };
  const fullH = Math.floor(h / 16) * 16, fullW = Math.floor(w / 16) * 16;
  let [top, bottom] = ends(h, (y) => isBusy(y * w, 1, w));
  let [left, right] = ends(w, (x) => isBusy(x, w, h));
  bottom = Math.min(bottom, fullH);
  right = Math.min(right, fullW);
  const height = bottom - top, width = right - left;
  if (Math.min(height, width) < MIN_SIDE || height * width < MIN_CONTENT * fullH * fullW) return null;
  if (fullH - height < EDGE_MIN && fullW - width < EDGE_MIN) return null;
  return [top, bottom, left, right];
}

/** The maps inside a box. Zero columns fill the width up to a multiple of 4 (see engine.js). */
export function cutMaps(maps, [top, bottom, left, right]) {
  return maps.map((m, i) => {
    const k = i ? 2 : 1;
    const h = (bottom - top) / k, used = (right - left) / k;
    const w = Math.ceil(used / 4) * 4;
    const data = new Float32Array(h * w);
    for (let y = 0; y < h; y++) {
      const from = (top / k + y) * m.w + left / k;
      data.set(m.data.subarray(from, from + used), y * w);
    }
    return { data, h, w };
  });
}
