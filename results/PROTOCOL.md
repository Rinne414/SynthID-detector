# Test protocol

Written on 2026-12-24, before any picture of the test sets was scored with this version.
Results are reported whatever they are; nothing is tuned afterwards. If something has to
change after the test, the new version needs new test pictures, and this file says so.

## Question

How often does version 2 name the right company for pictures from Google and OpenAI
models, and how often does it find a pattern in pictures that have none, as published and
after everyday edits?

## Fixed before the test

- The patterns in `docs/patterns.bin`, built from the sources in [DATASETS.md](DATASETS.md).
- The search: whole picture, then unscaled crops of known generator sizes, then unknown
  scale. It stops at the first find.
- The thresholds in `docs/patterns.json`. There are eight decisions (three patterns in each
  of the first two searches, two in the last). Each threshold is the value a Gumbel
  distribution, fitted to design pictures without a pattern, passes in 0.1 % of cases
  (`tools/calibrate.py`). Expected false finds: about 0.8 % per picture.

## Pictures

- The test sets are listed in `tools/sets.py` with `split="test"`. From each set the first
  pictures in file order are taken: 40 from sets with a pattern, 25 from other image
  models, 150 from each of the two photo sets, 25 web page screenshots; all of them where
  a set is smaller. The numbers are set by the time a full search takes.
- Exact copies (SHA-256) are used once. Every picture behind the first version's templates
  is left out, by hash, in all sets.
- `tools/check_overlap.py` compared the test sets with all 5,847 pictures behind the
  patterns and thresholds, by hash and by content. No photo and no AI picture is in both.
  Five web page screenshots show nearly the same page as one used for the thresholds.
- The labels are those of the datasets. Some may be wrong, and some pictures may have been
  edited by others before they were collected. That is not corrected.

## Edits

`tools/edits.py`, with random parameters seeded by the picture's hash.

- Pictures with a pattern: `original`, `jpeg75`, `jpeg50`, `crop_jpeg75`, `share` and
  `shot_jpeg85`, each on every picture.
- Pictures without a pattern: `original` on every picture, then one more run on the first
  75 of each photo set, 15 of each other image model and 25 web pages, in which each
  picture gets one of the other five edits, taking turns.

## What is reported

- Share found, by company and by set: the right company has to be named.
- False finds, separately for photos, other image models and web pages: any find counts.
- How often the other company was named for a picture with a pattern (added 2026-12-25).
- 95 % Wilson intervals. The goal is about 1 % false finds or fewer for photos and for
  other image models.

## Side by side

ArthurWarlop's SynthID-AI-Watermark-Detector v0.3 (commit `bc51321`), unmodified, with its
own patterns and thresholds, on a part of the same pictures and edits: the first 10 of each
set with a pattern under `original`, `jpeg75`, `share` and `shot_jpeg85`, and the first 10
of each set without one under `original`. Both detectors are compared on exactly these
files. It is limited to this part because of its running time. Some of these datasets were
used by that project in its own published tests.

## Also measured, but not a test

`viralio-nb3` (99 Nano Banana 3 pictures) was looked at during development because no other
public set of that model was found. Its result is reported as such.

## Change before the first result

The test was first started with about twice as many pictures. The computer crashed after
some 50 of them. Nobody had looked at their scores; they were set aside, and the test began
again from the start with the smaller numbers above, because it now has to run on four CPU
threads. Patterns, thresholds and program did not change.

## Change after the first test

The first test was complete on 2026-12-25. Its results are `results/RESULTS.md` in commit
`d757bc7`. They showed a gap. Screenshots of pictures of 1408 × 768
were found in 9 of 40 cases (`kaupane`) and 0 of 40 (`saunak`), those of other public sets
from the same models in 34 to 40 of 40. That shape was missing from the list the slow
search tries. With it, the scores of six more `kaupane` screenshots, not part of any test,
rose from 6.0-10.4 to 13.7-23.6.

The shape was added to the list. Nothing else in the program or the patterns changed.
What follows was written before anything was scored again:

- The thresholds of the slow search are set again by the same rule, from the same design
  pictures, with the added shape.
- `kaupane` and `saunak` led to the change, so they no longer count. The 101st to 140th
  picture of the same datasets take their place (`kaupane-b`, `saunak-b`), with all edits
  and all searches, and with the other detector on the first 10.
- Every other picture keeps its scores from the first test. Where nothing was clearly
  found, the slow search is repeated with the added shape alone, and the higher score
  counts, as in the changed program. For pictures without a pattern this can only add false
  finds.
- Not replaceable: `own-banana` has four pictures in this shape, and there are no others.

Checked afterwards: the complete changed program was run on 28 of the pictures whose scores
were put together from the two searches, those that changed and those closest to a
threshold. It decided the same in all 28.

## Commands

```bash
python tools/calibrate.py DESIGN.csv... --write
bash tools/run_test.sh 4 quick  # 4 CPU threads; "gpu" uses the graphics card
bash tools/run_test.sh 4 wide   # the slow search, for pictures without a find so far
bash tools/run_test.sh other PATH/src
python tools/report.py _data/wm/test/{quick,wide}-*.csv --other _data/wm/test/other-*.csv \
  --design DESIGN.csv... --date YYYY-MM-DD
```
