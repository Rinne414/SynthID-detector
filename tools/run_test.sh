#!/usr/bin/env bash
# The test of results/PROTOCOL.md, cut into parts. One of these, or several side by side:
#   bash tools/run_test.sh 3 quick      (whole pictures and unscaled crops, 3 threads)
#   bash tools/run_test.sh 3 wide       (then the slow search for what was not found)
#   bash tools/run_test.sh other PATH   (ArthurWarlop's detector, PATH = its src folder)
#   bash tools/run_test.sh addon PATH   (ai-watermark-addon, PATH = its folder)
# "gpu" instead of a number of threads uses the graphics card.
# Each takes parts nobody has taken yet. A part that was cut off continues when its folder
# in _data/wm/test/taken is removed. RUNNER replaces "python", e.g. with a wrapper.
set -eu
read -ra python <<<"${RUNNER:-python}"
cd "$(dirname "$0")/.."
out=${OUT:-_data/wm/test}
mkdir -p "$out/taken"
edits=jpeg75,jpeg50,crop_jpeg75,share,shot_jpeg85
ai=more/FLUX.2-pro,more/FLUX.2_max,more/Seedream-4.5,more/Seedream-5.0
ai=$ai,more/HunyuanImage-3.0,more/GLM-Image,more/kling_v2_1,more/Qwen-Image-2.0-pro
ai=$ai,more/midjourney
made=bench/nano-banana-2.0,bench/nano-banana-pro,bench/Imagen-4.0,bench/Imagen-4.0-Ultra
made=$made,kaupane-b,exdysa,saunak-b,own-banana,own-nb2,own-nbp,own-nb2lite
made=$made,own-gpt,weathon-gpt15,tungtom-gpt1,mega-gpt1

parts() { # name, number of parts, options
  local name=$1 count=$2 i
  shift 2
  for ((i = 0; i < count; i++)); do
    mkdir "$out/taken/$name-$i" 2>/dev/null || continue
    echo "$(date +%T) $name-$i"
    "${run[@]}" "$@" --split test --shard "$i" --shards "$count" --out "$out/$name-$i.csv"
  done
}

if [ "$1" = other ]; then
  run=("${python[@]}" tools/compare_other.py --package "$2")
  parts other-made 6 --sets "$made" --limit 10 --conditions original,jpeg75,share,shot_jpeg85
  parts other-none 6 --sets "$ai,flickr-b,web-pages-c" --limit 10
  exit
fi
if [ "$1" = addon ]; then
  run=("${python[@]}" tools/compare_other.py --addon "$2")
else
  run=("${python[@]}" tools/measure.py)
fi
[ "$1" = gpu ] || [ "$1" = addon ] || run+=(--threads "$1")
[ -z "${PATTERNS:-}" ] || run+=(--patterns "$PATTERNS")
with_pattern() { # name of the pass, options
  local pass=$1
  shift
  parts "$pass-made" 6 "$@" --sets "$made" --limit 40 --conditions "original,$edits"
  parts "$pass-nb3" 1 "$@" --sets viralio-nb3 --limit 80 --conditions "original,$edits"
  parts "$pass-early" 1 "$@" --sets yufan-gpt2 --limit 40 --conditions "original,$edits"
}
without_pattern() { # name of the pass, options
  local pass=$1
  shift
  parts "$pass-photos" 8 "$@" --sets flickr-b --limit 3000
  parts "$pass-ai" 4 "$@" --sets "$ai" --limit 100
  parts "$pass-web" 1 "$@" --sets web-pages-c --limit 200
  parts "$pass-photos-edited" 4 "$@" --sets flickr-b --limit 1000 --conditions "$edits" --rotate
  parts "$pass-ai-edited" 2 "$@" --sets "$ai" --limit 30 --conditions "$edits" --rotate
  parts "$pass-web-edited" 1 "$@" --sets web-pages-c --limit 60 --conditions "$edits" --rotate
}
if [ "$1" = addon ]; then
  with_pattern addon
  without_pattern addon
elif [ "${2:-quick}" = quick ]; then
  with_pattern quick --stages whole,native
  without_pattern quick --stages whole,native
else # the slow search: for every picture with a pattern that the first pass did not find ...
  with_pattern wide --stages wide --unless-found "$out"/quick-*.csv
  # ... and for some of the others
  parts wide-photos 8 --stages wide --sets flickr-b --limit 300
  parts wide-ai 4 --stages wide --sets "$ai" --limit 10
  parts wide-web 2 --stages wide --sets web-pages-c --limit 40
fi
