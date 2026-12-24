// Which original sizes are tried. Same rules as pattern_detector/hypotheses.py;
// the numbers come from patterns.json.

/** Native originals [height, width] an h x w image could be an unscaled crop of. */
export function nativeCrops(search, h, w) {
  const keep = search.min_native_side;
  return search.native_sizes
    .map(([ww, hh]) => [hh, ww])
    .filter(([hh, ww]) =>
      h <= hh && w <= ww && (h !== hh || w !== ww) && h >= keep * hh && w >= keep * ww);
}

/** Originals [height, width] tried for crops and screenshots of unknown scale. */
export function wideSearch(search, h, w) {
  const aspects = [...new Set(search.aspects.flatMap((r) => [r, 1 / r]))].sort((a, b) => a - b);
  const low = Math.floor(Math.log(Math.min(h, w) * 0.2) / search.step);
  const high = Math.ceil(Math.log(Math.max(h, w) * 5) / search.step);
  const originals = [];
  for (let k = low; k <= high; k++) {
    const height = Math.exp(k * search.step);
    for (const a of aspects) {
      const width = height * a;
      const seen = Math.min(h, height) * Math.min(w, width);
      if (seen >= search.min_kept * height * width && seen >= search.min_share * h * w) {
        originals.push([height, width]);
      }
    }
  }
  return originals;
}

export function refinements(search, [height, width]) {
  return search.refine_steps.flatMap((a) =>
    search.refine_steps.map((b) => [height * (1 + a), width * (1 + b)]));
}
