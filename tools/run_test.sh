#!/usr/bin/env bash
# The test of results/PROTOCOL.md, cut into parts. One of these, or several side by side:
#   bash tools/run_test.sh 3 quick      (whole pictures and unscaled crops, 3 threads)
#   bash tools/run_test.sh 3 wide       (then the slow search for what was not found)
#   bash tools/run_test.sh other PATH   (the other detector, PATH = its src folder)
# "gpu" instead of a number of threads uses the graphics card.
# Each takes parts nobody has taken yet. A part that was cut off continues when its folder
# in _data/wm/test/taken is removed. RUNNER replaces "python", e.g. with a wrapper.
set -eu
read -ra python <<<"${RUNNER:-python}"
cd "$(dirname "$0")/.."
out=${OUT:-_data/wm/test}
mkdir -p "$out/taken"
edits=jpeg75,jpeg50,crop_jpeg75,share,shot_jpeg85
ai=bench/FLUX.2-pro,bench/FLUX.2_max,bench/Seedream-4.5,bench/Seedream-5.0
ai=$ai,bench/HunyuanImage-3.0,bench/GLM-Image,bench/kling_v2_1,bench/Qwen-Image-2.0-pro
ai=$ai,midjourney-b,jorge-dalle3
photos=div2k,own-real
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
  parts other-none 6 --sets "$ai,$photos,web-pages-b" --limit 10
  exit
fi
run=("${python[@]}" tools/measure.py)
[ "$1" = gpu ] || run+=(--threads "$1")
[ -z "${PATTERNS:-}" ] || run+=(--patterns "$PATTERNS")
all() { # name of the pass, options: every picture and edit of the protocol
  local pass=$1
  shift
  parts "$pass-made" 6 "$@" --sets "$made" --limit 40 --conditions "original,$edits"
  parts "$pass-photos" 4 "$@" --sets "$photos" --limit 150
  parts "$pass-ai" 4 "$@" --sets "$ai" --limit 25
  parts "$pass-web" 1 "$@" --sets web-pages-b --limit 25
  parts "$pass-photos-edited" 2 "$@" --sets "$photos" --limit 75 --conditions "$edits" --rotate
  parts "$pass-ai-edited" 2 "$@" --sets "$ai" --limit 15 --conditions "$edits" --rotate
  parts "$pass-web-edited" 1 "$@" --sets web-pages-b --limit 25 --conditions "$edits" --rotate
  parts "$pass-nb3" 1 "$@" --sets viralio-nb3 --limit 80 --conditions "original,$edits"
  parts "$pass-early" 1 "$@" --sets yufan-gpt2 --limit 40 --conditions "original,$edits"
}
if [ "${2:-quick}" = quick ]; then
  all quick --stages whole,native
else # the slow search, for everything the first pass did not find
  all wide --stages wide --unless-found "$out"/quick-*.csv
fi
