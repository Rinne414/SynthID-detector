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

## Three more patterns

Written on 2026-12-25, before the scores of any new test picture were looked at. A first
draft of this section is in commit `69b0266`. Its test was stopped after a tenth, unread,
when pictures outside the test showed that the older models leave another pattern in every
size; the patterns were then made again and the test starts from the beginning.

The first test found 0 of 40 pictures of `bench/gpt-image-2`. They turned out to carry a
fixed pattern of their own, and so do pictures of GPT Image 1.5 and GPT Image 1, which the
test had counted as pictures without a pattern. They are probably not watermarks but a
trait of the models: they differ from size to size, the dataset with the GPT Image 2
pictures names its scores `v0518` while OpenAI announced its watermark on 2026-05-19, and
one picture from the web carries both such a pattern and the one of today's OpenAI models.

- Patterns added, from the sources in [DATASETS.md](DATASETS.md): `openai-1` (1024 × 1024,
  1024 × 1536 and 1536 × 1024), `openai-1.5` (1024 × 1024) and `openai-2-early`
  (1024 × 1024, two kinds). No public pictures were found for the other sizes of the last two.
  The patterns of one model are unrelated, so they are laid over each other and count as one.
- The three existing patterns and their thresholds stay.
- The added ones are tried in the first two searches only. The slow search would take almost
  twice as long with them, so screenshots of these pictures are not expected to be found.
- Six more decisions must not add many false finds. Their thresholds are the values passed
  in 0.02 % of cases instead of 0.1 %: about 0.9 % expected per picture in total. The design
  pictures are the first 60 of each set used before, without `gpt15-a`.
- One exception. Some of the 560 Qwen-Image-2.1 pictures in one of the sources, mostly
  toy-like figures, carry a trace of `openai-2-early`: up to 7.6 for a whole picture. Every
  other design picture stays below 4.8. The needed strength there is 8.5; the median of real
  pictures left out of the pattern is 53 to 58.
- 25 pictures each of seven other open models (BAGEL, BLIP3o-8B, LongCat-Image, OmniGen2,
  Qwen-Image, Qwen-Image-2512, Z-Image-Turbo) gave no find with the draft. Qwen-Image-2512
  came closest: 4.9 for Google's pattern, where 5.0 is needed.
- New test sets, all six edits, none from a source of the patterns: `weathon-gpt15`,
  `tungtom-gpt1` and `mega-gpt1` (40 pictures each) and `jorge-gpt1` (26). They are reported
  as a group of their own. The slow search cannot find these patterns; it is run on the
  first 10 of each set, to see whether it names something else.
- `openai-2-early` has no test: both sources known went into the pattern. 40 pictures of one
  of them (`yufan-gpt2`), not used for the pattern, are measured and reported as looked at.
- `bench/gpt-image-2`, `bench/GPT-Image-1` and `bench/GPT-Image-1.5` no longer count: the
  first two are sources of patterns, and all three were looked at.
- All other test pictures and edits are scored for the added patterns in the first two
  searches. The scores of the three existing patterns are kept, because nothing in them
  changed: 10,056 scores of design pictures came out the same again, within 0.006. All
  scores of a picture are put together before anything is decided (`tools/report.py`).
- The other detector is not run on the new sets. It has no pattern for these models.
- Looked at with drafts of the patterns: 25 pictures each of FLUX.2-pro and Seedream-4.5, 20
  of Nano Banana Pro, about 200 GPT pictures from the web, some of them in `own-gpt`, and
  pictures of the new sources that are not in the test.

## Correction after this test

`jorge-gpt1` was listed as GPT Image 1, a guess from the name and date of the dataset. One of
its 26 pictures was found. The signed C2PA record in every one of these files names
DALL-E, an older OpenAI model with no known pattern. The set is now `jorge-dalle3`, among the
pictures without a pattern, and is scored like those: 25 original files and 15 edited ones.
The one find counts as a false find, although it names the right company. The labels of the
other sets stay as they were, also where many pictures were missed.

## Fewer false finds

Written on 2026-12-26, before any new score was looked at.

Up to version 2.1 every decision had a false-find rate of 0.1 %, about 0.9 % per picture for
all searches together. The test of 2.1 named a company for 2 of 450 photos and 4 of 400
pictures of other AI models. The aim is now one false find in 1,000 pictures.

- The patterns and the search stay. Only the thresholds change.
- Rate per decision: 0.01 % for `google`, `google-2024` and `openai`, 0.002 % for the three
  older OpenAI patterns, whose real pictures score far higher. Together about 0.09 %.
- The threshold is the value a Gumbel distribution fitted to the design scores passes at that
  rate, but never below the highest score of a camera photo in the design. The minimum
  of 8.5 for `openai-2-early` stays.
- Design pictures: those used before; every picture without a pattern from the test of
  2.1, which is no test any more now that its false finds are known (`div2k`, `own-real`,
  the first 25 of each AI set, `web-pages-b` and `jorge-dalle3`); and 2,000 camera photos
  (`flickr-a`), first two searches only.
- The rates were chosen after a look at what they cost in pictures looked at before
  (`kaupane`, `saunak`, `viralio-nb3`) and in the test pictures of 2.1. At a tenth of the old
  rate, originals and screenshots lose little and small crops lose most. A hundredth
  would cost about twice as much.
- New test of the false finds, on pictures never scored: 3,000 camera photos (`flickr-b`, no
  photographer in common with `flickr-a`), 100 more of each of eight AI models and of
  Midjourney (`more/*`) and 200 more web pages (`web-pages-c`). First two searches on all
  originals, and on the first 1,000 photos, 30 pictures of each AI set and 60 web pages with one
  edit each, taking turns.
- The slow search takes a minute per picture on one processor thread. It runs on the first 300
  photos, 10 of each AI set and 40 web pages, unedited, and is reported apart. Its share of
  the false finds is therefore known less precisely.
- The pictures with a pattern are those of the test of 2.1. Their scores do not change, only
  what counts as found. Where the old threshold ended the search early and the new one does
  not, the slow search is run now.
- Whatever comes out is published. The thresholds are not moved again after this test.

Added after the test, which gave no false find: the thresholds of 2.1 would have named a company
for 7 of the 3,997 checks of photos, 3 of 1,170 of other AI pictures, 1 of 260 of web pages and
none of the 430 slow searches. `kaupane` and `saunak`, no test sets any more, got their first slow
search since it tries 1408 × 768; no other decision differs from an earlier run.

## A second detector for comparison

[ai-watermark-addon](https://github.com/s-gehring/ai-watermark-addon) 0.8.0 (commit
`0999cc4`) also looks for Google's and OpenAI's patterns. Its check is run with
`tools/compare_other.py --addon` on all test pictures and edits, with its own patterns and
threshold. In a browser it searches for crops only when its AI model finds the picture
suspicious; here it always does, so it can find more than in normal use, not less. Its other
checks (metadata, visible logos, the AI model) are not part of this comparison. It has no
pattern for GPT Image 1 and 1.5 and does not claim to find them.

## Commands

```bash
python tools/calibrate.py DESIGN.csv... --write
bash tools/run_test.sh 4 quick  # 4 CPU threads; "gpu" uses the graphics card
bash tools/run_test.sh 4 wide   # the slow search, for pictures without a find so far
bash tools/run_test.sh other PATH/src
bash tools/run_test.sh addon PATH
python tools/report.py _data/wm/test/{quick,wide}-*.csv --other _data/wm/test/other-*.csv \
  --addon _data/wm/test/addon-*.csv --design DESIGN.csv... --date YYYY-MM-DD
```
