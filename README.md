# Google / OpenAI picture check

Google's and OpenAI's image models leave a faint, fixed pattern in many of their pictures.
This finds it.

**[Open the page](https://rinne414.github.io/SynthID-detector/)** and drop a picture. It
runs in your browser and uploads nothing. There is also a [command line](#command-line).

Of three detectors tested on the same files, this one finds the most pictures
([numbers](#accuracy)).

"No pattern found" does not mean the picture is real: some pictures from these models are
missed, and other AI models leave no such pattern. This is a pattern match, not a SynthID
decoder. The [official checks](#official-checks) read the watermark itself.

## Accuracy

Tested on 2026-12-26 with pictures that were not used to build it. Pattern found:

| Picture | Google (325 pictures) | GPT Image 2 (40, from the web) | GPT Image 1 and 1.5 (120) |
|---|---|---|---|
| Original file | 97% | 85% | 89% |
| Saved as JPEG 75 | 91% | 85% | 89% |
| Saved as JPEG 50 | 79% | 80% | 89% |
| Resized to 50-100 %, JPEG 80-90 | 91% | 80% | 89% |
| Cropped, JPEG 75 | 69% | 60% | 85% |
| Screenshot, JPEG 85 | 83% | 78% | 0% |

The Google pictures come from two kinds of sources, and the second is closer to what is met on
the web. Of its 45 pictures 35 were already JPEG or WebP, and 32 are from Nano Banana 2 Lite:

| Google pictures from | Original | JPEG 75 | JPEG 50 | Resized | Cropped | Screenshot |
|---|---|---|---|---|---|---|
| Public datasets (280) | 99% | 94% | 84% | 95% | 75% | 88% |
| The maintainer's collection (45) | 80% | 71% | 51% | 67% | 31% | 51% |

Found by mistake:

| Pictures | False finds | 95 % interval |
|---|---|---|
| Real photos | 0 of 3,997 checks | 0.0-0.1 % |
| Other AI models: FLUX.2, Seedream, Midjourney, Qwen and others | 0 of 1,170 checks | 0.0-0.3 % |
| Screenshots of web pages | 0 of 260 checks | 0.0-1.5 % |
| Slow search for crops and screenshots, on a part of all these | 0 of 430 checks | 0.0-0.9 % |

The needed strengths were raised after the test of version 2.1, which had 6 false finds in 850
checks of photos and other AI pictures. What that costs was looked at on the Google and OpenAI pictures
above, so only the pictures of the second table are new.

The wrong company was named in 5 of 2,910 checks. All five are one picture. The add-on below
names Google for its original file too, so its label is probably wrong.

The same files with two other detectors,
[ai-watermark-addon](https://github.com/s-gehring/ai-watermark-addon) 0.8.0 and
[ArthurWarlop's](https://github.com/ArthurWarlop/SynthID-AI-Watermark-Detector) 0.3:

| Pictures | This version | ai-watermark-addon | ArthurWarlop * |
|---|---|---|---|
| Google, original file | 97% | 90% | 77% |
| Google, JPEG 75 | 91% | 75% | 53% |
| Google, JPEG 50 | 79% | 32% | not run |
| Google, resized, JPEG 80-90 | 91% | 57% | 8% |
| Google, cropped, JPEG 75 | 69% | 3% | not run |
| Google, screenshot, JPEG 85 | 83% | 0% | 0% |
| GPT Image 2, original file | 85% | 85% | 0% |
| GPT Image 2, JPEG 75 | 85% | 85% | 0% |
| GPT Image 2, JPEG 50 | 80% | 80% | not run |
| GPT Image 2, resized, JPEG 80-90 | 80% | 78% | 0% |
| GPT Image 2, cropped, JPEG 75 | 60% | 0% | not run |
| GPT Image 2, screenshot, JPEG 85 | 78% | 0% | 0% |
| GPT Image 1 and 1.5, original file | 89% | 0%, not made for it | not run |
| False finds | 0 of 5,427 ** | 0 of 5,427 | 0 of 110 |

\* Slower, so tried on fewer files: 93 from Google and 10 of GPT Image 2. On the same 93 this
version finds 95 %, 89 % (JPEG 75), 86 % (resized) and 81 % (screenshot).

\** The slow search ran on 430 of them, the add-on's search for crops on all.

A screenshot here shows the picture resized inside a window, not the picture alone. The add-on
also reads metadata and visible logos, which were not compared. The 6 GPT Image 2
originals missed here are missed by it too: one is the picture named above, the others may
carry no pattern. ArthurWarlop's does find Google's pattern in screenshots saved as PNG: 4 of
4 in a quick try.

Not tested: [gpt-image-synthid-detector](https://github.com/newideas99/gpt-image-synthid-detector),
a neural network for GPT Image 2, and
[raiw-source-classify](https://github.com/wiltodelta/raiw-source-classify), which names the likely
generator without looking for a watermark.

[Rules of the test](results/PROTOCOL.md), including what changed after its first run ·
[all results](results/RESULTS.md)

## Models

| Models | Original files found |
|---|---|
| Nano Banana, 2, Pro | 39 of 40, 42 of 43, 119 of 120 |
| Nano Banana, version not recorded | 9 of 10 |
| Nano Banana 2 Lite | 25 of 32 |
| Imagen 4, Imagen 4 Ultra | 40 of 40 each |
| GPT Image 2 | 34 of 40 from the web |
| GPT-4o and GPT Image 1 | 68 of 80, but not in screenshots |
| GPT Image 1.5 | 39 of 40, but not in screenshots, and only 1024 × 1024 |
| Nano Banana 3 * | 67 of 80 |
| Gemini 2.0 Flash * | 99 of 100, but not in screenshots or resized crops |
| GPT Image 2.5 * | 20 of 20, all 1254 × 1254 |
| GPT Image 2, early pictures, May 2026 or before * | 93 of 105, but not in screenshots, and only 1024 × 1024 |

\* Not in the test; measured [during development](results/DEVELOPMENT.md). Nano Banana 2.1 is
untested, because no public picture set was found. DALL-E 3 leaves no pattern that is known.

## Limits

- Both sides need at least 128 pixels.
- In a crop or screenshot, at least half of the original must be visible and fill a fifth of
  the picture.
- A new model may leave a different pattern.
- The edits in the test were made by a program. Pictures sent through real apps, such as LINE or
  Instagram, were not tested.
- Some Qwen-Image-2.1 pictures carry a trace of the early GPT Image 2 pattern. All 560 tried
  stayed below the needed strength (at most 7.6 of 8.5).
- Do not use it as the only proof of anything.

## Command line

Python 3.10 or later.

```bash
pip install -r requirements.txt
python detect.py check picture.jpg
python detect.py check -v folder/          # every score, whole folders
python detect.py check --json *.png
python detect.py check --quick folder/     # skip screenshots and resized crops
```

```
picture.jpg: FOUND Google pattern, whole picture (strength 16.5, needed 5.8)
photo.jpg: not found
```

Strength is in standard deviations of the noise; `-t` sets the needed strength. A picture
takes under a second, or about 20 seconds when nothing is found at first (5 to 15 in the
browser).

Exit codes: `0` nothing found, `1` unreadable file, `2` Google, `3` OpenAI, `4` your own
pattern. With several files, the first find counts.

To look for the pattern of another model, build it from 15 or more complete pictures
([how well that works](results/DEVELOPMENT.md)):

```bash
python detect.py build --source mymodel=folder/
```

`gen_reference.py` makes such pictures through the Gemini API (paid key).

## How it works

1. The picture is cut into 8 × 8 blocks, as in a JPEG. Every frequency gets a score: large
   where a faint signal would show, zero where compression has removed everything.
2. The pattern is the average of these scores over hundreds of pictures. What they show
   cancels out, what they share stays.
3. Picture and pattern are compared at every offset. A match gives one sharp peak. First the
   whole picture is tried, then crops, then about 4,000 scales and formats for screenshots.
4. The needed strengths were set on pictures without a pattern, then fixed before the test.

The patterns of GPT Image 1, 1.5 and early 2 are probably no watermark but a trait of the
models: most of the pictures are older than OpenAI's
[watermark](https://openai.com/index/advancing-content-provenance), and each of the three
sizes of GPT Image 1 has a pattern of its own.

`pattern_detector/` is the Python version, `docs/` the page. The tests check that both get
the same strengths. For crops and screenshots the page stops at the first match, so its
strength can be lower. The page's backgrounds are the patterns themselves, enlarged.

## Where this comes from

- **December 2025:** [reverse-SynthID](https://github.com/aloshdenny/reverse-SynthID)
  showed that averaging Gemini pictures brings out a fixed pattern.
- **16 May 2026:** this project started from that idea, with three templates made from 12 to
  14 pictures each. They recognised only those pictures: 0 of 33 new ones were found. The
  README said so from July, the page not until version 2.
- **16 December 2026:** Arthur Warlop published
  [SynthID-AI-Watermark-Detector](https://github.com/ArthurWarlop/SynthID-AI-Watermark-Detector),
  with patterns from public datasets that recognise new pictures.
- **24 December 2026:** version 2 of this project, a new program with patterns averaged from
  public datasets, partly the same ones. No code or pattern files come from the other two.

[Pictures used, with licences](results/DATASETS.md). `tools/build_patterns.py` rebuilds the
patterns from them.

## Official checks

They are more reliable. The picture is uploaded.

- Google: ask the Gemini app, or use the [SynthID Detector](https://synthid.com)
- OpenAI: [Verify](https://openai.com/verify). Its watermark
  [does not cover](https://help.openai.com/en/articles/8912793-c2pa-and-synthid-in-openai-generated-images)
  GPT Image 1 and 1.5 pictures from the API.

## Also here

[`ai_detector/`](ai_detector/README.md) is a separate experiment that asks "does this look
AI-generated?" without a pattern. Tests: `python -m pytest`.

MIT licence, see [LICENSE](LICENSE).
