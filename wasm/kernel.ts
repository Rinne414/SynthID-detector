// The inner loops of docs/engine.js, written in AssemblyScript with 128-bit SIMD.
// Build (writes docs/kernel.wasm):
//   npx assemblyscript@0.28.21 wasm/kernel.ts -o docs/kernel.wasm -O3 --noAssert \
//     --runtime stub --enable simd --initialMemory 32 --use abort=
//
// Every argument is a byte address or a count. Grids are N x N float32 values, row by row.
// JavaScript owns the memory above RESERVED; the part below it holds the tables used here.

const N: i32 = 512;
const SIDE: usize = 512; // N as an address type
const ROW: usize = SIDE * 4;
const GRID: usize = SIDE * ROW;
const WIDE: usize = 8; // columns transformed together
const LINE: usize = WIDE * 4;
const PLANE: usize = SIDE * LINE; // one buffer of WIDE columns

const TWIDDLES: usize = 65536; // 6 float32 per group: (cos, sin) for k = 1, 2, 3
const BUFFER_A: usize = TWIDDLES + 16384;
const BUFFER_B: usize = BUFFER_A + 2 * PLANE;
export const RESERVED: usize = BUFFER_B + 2 * PLANE;

export function init(): void {
  let at = TWIDDLES;
  for (let length = N; length > 2; length >>= 2) {
    for (let p = 0; p < length >> 2; p++) {
      for (let k = 1; k < 4; k++) {
        const angle: f64 = (-2.0 * Math.PI * p * k) / length;
        store<f32>(at, <f32>Math.cos(angle));
        store<f32>(at + 4, <f32>Math.sin(angle));
        at += 8;
      }
    }
  }
}

// @ts-ignore: decorator
@inline
function vec(p: usize): v128 {
  return v128.load(p);
}

/** One radix-4 pass over WIDE columns; re is at `a`, im at `a + PLANE`. */
function radix4(a: usize, b: usize, part: i32, stride: i32, table: usize): void {
  const jump: usize = <usize>(part * stride) * LINE;
  const step: usize = <usize>stride * LINE;
  let i0 = a;
  let o = b;
  for (let p = 0; p < part; p++, table += 24) {
    const w1r = v128.load32_splat(table), w1i = v128.load32_splat(table + 4);
    const w2r = v128.load32_splat(table + 8), w2i = v128.load32_splat(table + 12);
    const w3r = v128.load32_splat(table + 16), w3i = v128.load32_splat(table + 20);
    for (let end = i0 + step; i0 < end; i0 += 16, o += 16) {
      const i1 = i0 + jump, i2 = i1 + jump, i3 = i2 + jump;
      const r0 = vec(i0), r1 = vec(i1), r2 = vec(i2), r3 = vec(i3);
      const m0 = vec(i0 + PLANE), m1 = vec(i1 + PLANE), m2 = vec(i2 + PLANE), m3 = vec(i3 + PLANE);
      const sr = f32x4.add(r0, r2), si = f32x4.add(m0, m2);
      const dr = f32x4.sub(r0, r2), di = f32x4.sub(m0, m2);
      const tr = f32x4.add(r1, r3), ti = f32x4.add(m1, m3);
      const ur = f32x4.sub(m1, m3), ui = f32x4.sub(r3, r1);
      const o1 = o + step, o2 = o1 + step, o3 = o2 + step;
      v128.store(o, f32x4.add(sr, tr));
      v128.store(o + PLANE, f32x4.add(si, ti));
      const xr = f32x4.add(dr, ur), xi = f32x4.add(di, ui);
      v128.store(o1, f32x4.sub(f32x4.mul(xr, w1r), f32x4.mul(xi, w1i)));
      v128.store(o1 + PLANE, f32x4.add(f32x4.mul(xr, w1i), f32x4.mul(xi, w1r)));
      const yr = f32x4.sub(sr, tr), yi = f32x4.sub(si, ti);
      v128.store(o2, f32x4.sub(f32x4.mul(yr, w2r), f32x4.mul(yi, w2i)));
      v128.store(o2 + PLANE, f32x4.add(f32x4.mul(yr, w2i), f32x4.mul(yi, w2r)));
      const zr = f32x4.sub(dr, ur), zi = f32x4.sub(di, ui);
      v128.store(o3, f32x4.sub(f32x4.mul(zr, w3r), f32x4.mul(zi, w3i)));
      v128.store(o3 + PLANE, f32x4.add(f32x4.mul(zr, w3i), f32x4.mul(zi, w3r)));
    }
    o += 3 * step;
  }
}

/** The last pass has length 2, where every twiddle factor is 1. */
function radix2(a: usize, b: usize): void {
  const jump: usize = (SIDE / 2) * LINE;
  for (let half: usize = 0; half < 2; half++) {
    const from = a + half * PLANE, to = b + half * PLANE;
    for (let i: usize = 0; i < jump; i += 16) {
      const x = vec(from + i), y = vec(from + i + jump);
      v128.store(to + i, f32x4.add(x, y));
      v128.store(to + i + jump, f32x4.sub(x, y));
    }
  }
}

/** Copy WIDE columns out of a grid. */
function gather(grid: usize, to: usize): void {
  for (let y = 0; y < N; y++, grid += ROW, to += LINE) {
    v128.store(to, vec(grid));
    v128.store(to + 16, vec(grid + 16));
  }
}

/** Write WIDE transformed columns as rows of the output grid. */
function scatter(from: usize, grid: usize): void {
  for (let half = 0; half < 2; half++, from += 16, grid += 4 * ROW) {
    for (let y: usize = 0; y < SIDE; y += 4) {
      const p = from + y * LINE, q = grid + y * 4;
      const a = vec(p), b = vec(p + LINE), c = vec(p + 2 * LINE), d = vec(p + 3 * LINE);
      const ab = v128.shuffle<f32>(a, b, 0, 4, 1, 5), cd = v128.shuffle<f32>(c, d, 0, 4, 1, 5);
      const ef = v128.shuffle<f32>(a, b, 2, 6, 3, 7), gh = v128.shuffle<f32>(c, d, 2, 6, 3, 7);
      v128.store(q, v128.shuffle<f64>(ab, cd, 0, 2));
      v128.store(q + ROW, v128.shuffle<f64>(ab, cd, 1, 3));
      v128.store(q + 2 * ROW, v128.shuffle<f64>(ef, gh, 0, 2));
      v128.store(q + 3 * ROW, v128.shuffle<f64>(ef, gh, 1, 3));
    }
  }
}

/**
 * FFT along the columns, written transposed: out[column][frequency]. Swap re and im for
 * the inverse. Groups of 8 columns with nothing set in `mask` (one byte each) are
 * skipped; their output rows are cleared when `clear` is set.
 */
export function fftColumns(
  re: usize, im: usize, outRe: usize, outIm: usize, mask: usize, clear: bool,
): void {
  for (let x: usize = 0; x < SIDE; x += WIDE) {
    if (mask && load<u64>(mask + x) == 0) {
      if (clear) {
        memory.fill(outRe + x * ROW, 0, <i32>(WIDE * ROW));
        memory.fill(outIm + x * ROW, 0, <i32>(WIDE * ROW));
      }
      continue;
    }
    gather(re + x * 4, BUFFER_A);
    gather(im + x * 4, BUFFER_A + PLANE);
    let a = BUFFER_A, b = BUFFER_B, table = TWIDDLES, stride = 1;
    for (let length = N; length > 2; length >>= 2, stride <<= 2) {
      radix4(a, b, length >> 2, stride, table);
      table += (length >> 2) * 24;
      const t = a;
      a = b;
      b = t;
    }
    radix2(a, b);
    scatter(b, outRe + x * ROW);
    scatter(b + PLANE, outIm + x * ROW);
  }
}

/** to[i] += weight * from[i] for `count` values (a multiple of 4). */
export function addScaled(from: usize, to: usize, count: i32, weight: f32): void {
  const w = f32x4.splat(weight);
  for (const end = from + (<usize>count << 2); from < end; from += 16, to += 16) {
    v128.store(to, f32x4.add(vec(to), f32x4.mul(vec(from), w)));
  }
}

/** Transpose N rows of `width` values into `width` rows of N values. */
export function transposeRows(from: usize, to: usize, width: i32): void {
  const B = 16;
  for (let by = 0; by < N; by += B) {
    for (let bx = 0; bx < width; bx += B) {
      const right = min(width, bx + B);
      for (let y = by; y < by + B; y++) {
        for (let x = bx; x < right; x++) {
          store<f32>(to + (<usize>(x * N + y) << 2), load<f32>(from + (<usize>(y * width + x) << 2)));
        }
      }
    }
  }
}

// @ts-ignore: decorator
@inline
function reversed(p: usize): v128 {
  const v = vec(p);
  return v128.shuffle<f32>(v, v, 3, 2, 1, 0);
}

/**
 * Multiply the image spectra by two pattern spectra and pack the two real-valued
 * comparisons into one complex spectrum (first pattern real, second imaginary).
 * image, first, second: 4 grids each (re, im of Y + i Cb, then re, im of Cr).
 * The sums of squares go to `sums` (two float64).
 */
export function compare(image: usize, first: usize, second: usize, out: usize, sums: usize): void {
  let sum0: f64 = 0, sum1: f64 = 0;
  for (let v = 0; v <= N / 2; v++) {
    const mirror = (N - v) % N;
    const f = <usize>v * ROW, g = <usize>mirror * ROW;
    const own = v == mirror; // rows 0 and N/2 are their own mirror image
    const last = own ? N / 2 : N - 1;
    pairScalar(image, first, second, out, f, g, own);
    sum0 += partial0 * (own ? 1 : 2);
    sum1 += partial1 * (own ? 1 : 2);
    if (own) {
      // frequency N/2 is its own mirror image too
      pairScalar(image, first, second, out, f + (N / 2) * 4, g + (N / 2) * 4, true);
      sum0 += partial0;
      sum1 += partial1;
    }
    let u = 1;
    for (; u + 3 <= last - (own ? 1 : 0); u += 4) {
      const p = f + (<usize>u << 2), q = g + (<usize>(N - u - 3) << 2);
      pairVector(image, first, second, out, p, q);
      sum0 += 2 * partial0;
      sum1 += 2 * partial1;
    }
    for (; u <= last - (own ? 1 : 0); u++) {
      pairScalar(image, first, second, out, f + (<usize>u << 2), g + (<usize>(N - u) << 2), false);
      sum0 += 2 * partial0;
      sum1 += 2 * partial1;
    }
  }
  store<f64>(sums, sum0);
  store<f64>(sums + 8, sum1);
}

let partial0: f64 = 0;
let partial1: f64 = 0;

// @ts-ignore: decorator
@inline
function productRe(image: usize, pattern: usize, p: usize): f32 {
  return load<f32>(image + p) * load<f32>(pattern + p) +
    load<f32>(image + GRID + p) * load<f32>(pattern + GRID + p) +
    load<f32>(image + 2 * GRID + p) * load<f32>(pattern + 2 * GRID + p) +
    load<f32>(image + 3 * GRID + p) * load<f32>(pattern + 3 * GRID + p);
}

// @ts-ignore: decorator
@inline
function productIm(image: usize, pattern: usize, p: usize): f32 {
  return load<f32>(image + p) * load<f32>(pattern + GRID + p) -
    load<f32>(image + GRID + p) * load<f32>(pattern + p) +
    load<f32>(image + 2 * GRID + p) * load<f32>(pattern + 3 * GRID + p) -
    load<f32>(image + 3 * GRID + p) * load<f32>(pattern + 2 * GRID + p);
}

function pairScalar(
  image: usize, first: usize, second: usize, out: usize, p: usize, q: usize, same: bool,
): void {
  const ar = (productRe(image, first, p) + productRe(image, first, q)) * 0.5;
  const ai = (productIm(image, first, p) - productIm(image, first, q)) * 0.5;
  const br = (productRe(image, second, p) + productRe(image, second, q)) * 0.5;
  const bi = (productIm(image, second, p) - productIm(image, second, q)) * 0.5;
  store<f32>(out + p, ar - bi);
  store<f32>(out + GRID + p, ai + br);
  if (p != q) {
    store<f32>(out + q, ar + bi);
    store<f32>(out + GRID + q, br - ai);
  }
  partial0 = <f64>(ar * ar + ai * ai);
  partial1 = <f64>(br * br + bi * bi);
  if (same && p != q) unreachable();
}

function pairVector(
  image: usize, first: usize, second: usize, out: usize, p: usize, q: usize,
): void {
  const pr = vec(image + p), pi = vec(image + GRID + p);
  const ps = vec(image + 2 * GRID + p), pt = vec(image + 3 * GRID + p);
  const qr = reversed(image + q), qi = reversed(image + GRID + q);
  const qs = reversed(image + 2 * GRID + q), qt = reversed(image + 3 * GRID + q);
  const half = f32x4.splat(0.5);
  let ar = f32x4.splat(0), ai = ar, br = ar, bi = ar;
  for (let n = 0; n < 2; n++) {
    const t = n ? second : first;
    const tr = vec(t + p), ti = vec(t + GRID + p), ts = vec(t + 2 * GRID + p), tt = vec(t + 3 * GRID + p);
    const ur = reversed(t + q), ui = reversed(t + GRID + q);
    const us = reversed(t + 2 * GRID + q), ut = reversed(t + 3 * GRID + q);
    const fr = sum4(f32x4.mul(pr, tr), f32x4.mul(pi, ti), f32x4.mul(ps, ts), f32x4.mul(pt, tt));
    const gr = sum4(f32x4.mul(qr, ur), f32x4.mul(qi, ui), f32x4.mul(qs, us), f32x4.mul(qt, ut));
    const fi = f32x4.sub(
      f32x4.add(f32x4.mul(pr, ti), f32x4.mul(ps, tt)),
      f32x4.add(f32x4.mul(pi, tr), f32x4.mul(pt, ts)),
    );
    const gi = f32x4.sub(
      f32x4.add(f32x4.mul(qr, ui), f32x4.mul(qs, ut)),
      f32x4.add(f32x4.mul(qi, ur), f32x4.mul(qt, us)),
    );
    const hr = f32x4.mul(f32x4.add(fr, gr), half), hi = f32x4.mul(f32x4.sub(fi, gi), half);
    if (n) {
      br = hr;
      bi = hi;
    } else {
      ar = hr;
      ai = hi;
    }
  }
  v128.store(out + p, f32x4.sub(ar, bi));
  v128.store(out + GRID + p, f32x4.add(ai, br));
  const mr = f32x4.add(ar, bi), mi = f32x4.sub(br, ai);
  v128.store(out + q, v128.shuffle<f32>(mr, mr, 3, 2, 1, 0));
  v128.store(out + GRID + q, v128.shuffle<f32>(mi, mi, 3, 2, 1, 0));
  partial0 = across(f32x4.add(f32x4.mul(ar, ar), f32x4.mul(ai, ai)));
  partial1 = across(f32x4.add(f32x4.mul(br, br), f32x4.mul(bi, bi)));
}

// @ts-ignore: decorator
@inline
function sum4(a: v128, b: v128, c: v128, d: v128): v128 {
  return f32x4.add(f32x4.add(a, b), f32x4.add(c, d));
}

// @ts-ignore: decorator
@inline
function across(v: v128): f64 {
  return <f64>(f32x4.extract_lane(v, 0) + f32x4.extract_lane(v, 1) +
    f32x4.extract_lane(v, 2) + f32x4.extract_lane(v, 3));
}
