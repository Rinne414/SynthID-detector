// Correlates score maps with the stored patterns. Same method as pattern_detector/engine.py:
// the maps are dropped onto a FRAME x FRAME grid at the scale of an assumed original size,
// wrapped around, and compared with a pattern at every offset by FFT. Results are in
// standard deviations of the comparison itself (z). The inner loops run in kernel.wasm
// (source: wasm/kernel.ts). Grids are stored transposed: index [x * FRAME + y].

export const FRAME = 512;
const N = FRAME;
const GRID = N * N * 4;
const SLACK = 3;

/** Offsets (frame pixels) at which the image and the original overlap fully. */
export function offsets(size, original) {
  const span = ((original - size) * N) / original;
  const low = Math.floor(Math.min(0, span)) - SLACK;
  const high = Math.ceil(Math.max(0, span)) + SLACK;
  const mask = new Uint8Array(N);
  for (let k = low; k <= Math.min(high, low + N - 1); k++) mask[((k % N) + N) % N] = 1;
  return mask;
}

/** For every sample, the frame positions and weights it is added to. */
function foldTaps(size, scale) {
  const reach = Math.max(1, scale);
  const count = Math.ceil(2 * reach);
  const at = new Int32Array(size * count);
  const weight = new Float64Array(size * count);
  for (let i = 0; i < size; i++) {
    const centre = (i + 0.5) * scale - 0.5;
    const first = Math.floor(centre - reach) + 1;
    for (let t = 0; t < count; t++) {
      const v = Math.max(0, 1 - Math.abs(first + t - centre) / reach) / reach;
      at[i * count + t] = (((first + t) % N) + N) % N;
      weight[i * count + t] = v;
    }
  }
  return { count, at, weight };
}

export class Engine {
  /**
   * module: compiled kernel.wasm; patterns: {name: Int8Array of 3 planes (Y, Cb, Cr)}
   */
  constructor(module, patterns) {
    this.kernel = new WebAssembly.Instance(module, {}).exports;
    this.kernel.init();
    this.names = Object.keys(patterns);
    this.end = this.kernel.RESERVED.value;
    this.masks = this.reserve(2 * N);
    this.sums = this.reserve(16);
    this.frame = this.reserve(4 * GRID); // Y, Cb, Cr, zero; later their spectra
    this.work = this.reserve(2 * GRID);
    this.result = this.reserve(2 * GRID);
    this.spectra = {};
    for (const [name, planes] of Object.entries(patterns)) {
      for (let c = 0; c < 3; c++) {
        const grid = this.floats(this.frame + c * GRID, N * N);
        for (let y = 0; y < N; y++) {
          for (let x = 0; x < N; x++) grid[x * N + y] = planes[c * N * N + y * N + x];
        }
      }
      this.transform(0);
      this.spectra[name] = this.reserve(4 * GRID);
      this.floats(this.spectra[name], 4 * N * N).set(this.floats(this.frame, 4 * N * N));
    }
    this.dynamic = this.end; // from here on the memory belongs to the current image
  }

  reserve(bytes) {
    const at = this.end;
    this.end += Math.ceil(bytes / 16) * 16;
    const missing = this.end - this.kernel.memory.buffer.byteLength;
    if (missing > 0) this.kernel.memory.grow(Math.ceil(missing / 65536));
    return at;
  }

  floats(at, count) {
    return new Float32Array(this.kernel.memory.buffer, at, count);
  }

  /** Makes the score maps of an image current. The width of every map is a multiple of 4. */
  load(maps) {
    this.end = this.dynamic;
    this.maps = maps.map(({ data, h, w }) => {
      const at = this.reserve(data.length * 4);
      this.floats(at, data.length).set(data);
      return { at, h, w, rows: this.reserve(N * w * 4), half: this.reserve(N * w * 4) };
    });
  }

  /** Map rows onto the frame for one original height. Returns the frame rows touched. */
  dropRows(height) {
    const filled = new Uint8Array(N);
    this.maps.forEach(({ at: from, h, w, rows, half }, i) => {
      const { count, at, weight } = foldTaps(h, (N / height) * (i ? 2 : 1));
      this.floats(rows, N * w).fill(0);
      for (let y = 0, t = 0; y < h; y++) {
        for (let k = 0; k < count; k++, t++) {
          if (weight[t] === 0) continue;
          filled[at[t]] = 1;
          this.kernel.addScaled(from + y * w * 4, rows + at[t] * w * 4, w, weight[t]);
        }
      }
      this.kernel.transposeRows(rows, half, w);
    });
    return filled;
  }

  /** Map columns onto the frame for one original width. */
  dropCols(width) {
    this.maps.forEach(({ w, half }, i) => {
      const { count, at, weight } = foldTaps(w, (N / width) * (i ? 2 : 1));
      const grid = this.frame + i * GRID;
      this.floats(grid, N * N).fill(0);
      for (let x = 0, t = 0; x < w; x++) {
        for (let k = 0; k < count; k++, t++) {
          if (weight[t] === 0) continue;
          this.kernel.addScaled(half + x * N * 4, grid + at[t] * N * 4, N, weight[t]);
        }
      }
    });
  }

  /** Spectra of the frame (Y + i Cb and Cr), in place. `mask`: address of the filled rows. */
  transform(mask) {
    this.floats(this.frame + 3 * GRID, N * N).fill(0);
    for (const re of [this.frame, this.frame + 2 * GRID]) {
      this.kernel.fftColumns(re, re + GRID, this.work, this.work + GRID, mask, 1);
      this.kernel.fftColumns(this.work, this.work + GRID, re, re + GRID, 0, 0);
    }
  }

  setMask(slot, mask) {
    if (!mask) return 0;
    new Uint8Array(this.kernel.memory.buffer, this.masks + slot * N, N).set(mask);
    return this.masks + slot * N;
  }

  /**
   * Compares the frame with one or two patterns. Afterwards the first half of `result`
   * holds the comparison with the first pattern and the second half that with the second,
   * by offset [x * FRAME + y]; only the x offsets in `across` are finished.
   * Returns the spread of each.
   */
  compare(names, filled, across) {
    const { kernel, work, result, sums } = this;
    this.transform(this.setMask(0, filled));
    const [first, second] = [names[0], names[names.length - 1]].map((n) => this.spectra[n]);
    kernel.compare(this.frame, first, second, result, sums);
    // swapping the real and imaginary parts turns the forward transform into the inverse
    kernel.fftColumns(result + GRID, result, work + GRID, work, 0, 0);
    kernel.fftColumns(work + GRID, work, result + GRID, result, this.setMask(1, across), 0);
    return Array.from(new Float64Array(kernel.memory.buffer, sums, 2), (v) => Math.sqrt(v) + 1e-10);
  }

  /** Highest z of comparison n within the allowed offsets, and where it is. */
  peak(n, spread, down, across) {
    const map = this.floats(this.result + n * GRID, N * N);
    let best = -Infinity, at = 0;
    for (let x = 0; x < N; x++) {
      if (!across[x]) continue;
      for (let y = 0; y < N; y++) {
        if (down[y] && map[x * N + y] > best) {
          best = map[x * N + y];
          at = x * N + y;
        }
      }
    }
    return { z: best / spread, at };
  }

  /** z values around an offset, for the picture of the match (side x side, row by row). */
  around(n, spread, at, side) {
    const map = this.floats(this.result + n * GRID, N * N);
    const out = new Float32Array(side * side);
    const x0 = Math.floor(at / N) - (side >> 1), y0 = (at % N) - (side >> 1);
    for (let y = 0; y < side; y++) {
      for (let x = 0; x < side; x++) {
        out[y * side + x] = map[((x0 + x + N) % N) * N + ((y0 + y + N) % N)] / spread;
      }
    }
    return out;
  }

  /**
   * Highest z per pattern and original size, for the loaded image.
   * size: [h, w] of the image; originals: [[height, width]]. Returns {name: number[]}.
   */
  peaks(size, originals, names) {
    const best = Object.fromEntries(names.map((n) => [n, []]));
    let lastHeight = NaN, down = null, filled = null;
    for (const [height, width] of originals) {
      if (height !== lastHeight) {
        filled = this.dropRows(height);
        down = offsets(size[0], height);
        lastHeight = height;
      }
      const across = offsets(size[1], width);
      for (const pair of pairs(names)) {
        this.dropCols(width);
        const spread = this.compare(pair, filled, across);
        pair.forEach((name, n) => best[name].push(this.peak(n, spread[n], down, across).z));
      }
    }
    return best;
  }

  /** The whole picture in its eight orientations: {name: {z, patch}} near offset zero. */
  whole(height, width, side) {
    const near = offsets(N, N);
    const best = {};
    this.dropRows(height);
    this.dropCols(width);
    const upright = this.floats(this.frame, 3 * N * N).slice();
    for (let turn = 0; turn < 8; turn++) {
      for (const pair of pairs(this.names)) {
        for (let c = 0; c < 3; c++) {
          const plane = upright.subarray(c * N * N, (c + 1) * N * N);
          orient(plane, this.floats(this.frame + c * GRID, N * N), turn);
        }
        const spread = this.compare(pair, null, null);
        pair.forEach((name, n) => {
          const { z, at } = this.peak(n, spread[n], near, near);
          if (!best[name] || z > best[name].z) {
            best[name] = { z, patch: this.around(n, spread[n], at, side) };
          }
        });
      }
    }
    return best;
  }

  /** Picture of the match for one original size. */
  patch(size, [height, width], name, side) {
    const filled = this.dropRows(height);
    this.dropCols(width);
    const spread = this.compare([name], filled, null);
    const { at } = this.peak(0, spread[0], offsets(size[0], height), offsets(size[1], width));
    return this.around(0, spread[0], at, side);
  }
}

function pairs(names) {
  return names.flatMap((_, i) => (i % 2 ? [] : [names.slice(i, i + 2)]));
}

function orient(from, to, turn) {
  for (let y = 0; y < N; y++) {
    const yy = turn & 1 ? N - 1 - y : y;
    for (let x = 0; x < N; x++) {
      const xx = turn & 2 ? N - 1 - x : x;
      to[y * N + x] = turn & 4 ? from[xx * N + yy] : from[yy * N + xx];
    }
  }
}
