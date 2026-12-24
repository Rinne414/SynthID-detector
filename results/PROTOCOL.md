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

## Commands

```bash
python tools/calibrate.py DESIGN.csv... --write
bash tools/run_test.sh 4 quick  # 4 CPU threads; "gpu" uses the graphics card
bash tools/run_test.sh 4 wide   # the slow search, for pictures without a find so far
bash tools/run_test.sh other PATH/src
python tools/report.py _data/wm/test/{quick,wide}-*.csv --other _data/wm/test/other-*.csv \
  --design DESIGN.csv... --date YYYY-MM-DD
```
