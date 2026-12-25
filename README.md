# Google and OpenAI pattern check

Many pictures from Google's and OpenAI's image models carry a fixed pattern. It is too faint
to see, but nearly the same from picture to picture, so it can be looked for. This tool does
that.

**[Open the page](https://rinne414.github.io/SynthID-detector/)**, drop a picture, and it
says "Google pattern found", "OpenAI pattern found" or "Not found". Everything is computed
in your browser and the picture stays on your device. The same check runs on the
[command line](#command-line).

- **Found** means that the picture, or a picture inside it, came out of one of the models
  listed below. False finds happen; see the test.
- **Not found does not mean that a picture is real.** Many OpenAI pictures are missed even as
  original files, compression or editing can erase the pattern, and other AI models leave
  nothing to find here.
- The tool does not decode SynthID, Google's watermark. The pattern may be the watermark
  itself or another trace of how these models make pictures. For a reading of the real
  watermark, use the [official checks](#official-checks).

## How well it works

Tested on 2026-12-25 with pictures that took no part in building the patterns or setting
the needed strengths. How often the right company was named:

| Picture | Google (325 pictures) | OpenAI, collected on the web | OpenAI, a set of 1024 × 1024 |
|---|---|---|---|
| Original file | 97% | 34 of 40 | 0 of 40 |
| Saved as JPEG 75 | 94% | 34 of 40 | 0 of 40 |
| Saved as JPEG 50 | 85% | 31 of 40 | 0 of 40 |
| Resized to 50-100 %, JPEG 80-90 | 93% | 34 of 40 | 1 of 40 |
| Cropped, JPEG 75 | 78% | 28 of 40 | 0 of 40 |
| Screenshot, JPEG 85 | 85% | 31 of 40 | 0 of 40 |

The page shows the two OpenAI sets together: 42 % for original files.

How often a pattern was "found" in pictures that have none. Many of these pictures were
checked twice, as the original file and after one of the edits above:

| Pictures | False finds | 95 % interval |
|---|---|---|
| Real photos | 2 of 450 checks (0.4 %) | 0.1-1.6 % |
| Other AI models: FLUX.2, Seedream, Midjourney, Qwen, older GPT Image and others | 3 of 440 checks (0.7 %) | 0.2-2.0 % |
| Screenshots of web pages | 0 of 50 checks | 0-7.1 % |

The wrong company was named in 6 of 2,430 checks. Five of these are one picture from the
OpenAI folder that matches the Google pattern strongly and may be filed wrongly.

Side by side with version 0.3 of
[ArthurWarlop's detector](https://github.com/ArthurWarlop/SynthID-AI-Watermark-Detector),
unmodified, on the same files (a part of the test, because of its running time):

| Pictures | This version | ArthurWarlop v0.3 |
|---|---|---|
| Google, original file | 88 of 93 | 72 of 93 |
| Google, JPEG 75 | 84 of 93 | 49 of 93 |
| Google, resized, JPEG 80-90 | 83 of 93 | 7 of 93 |
| Google, screenshot, JPEG 85 | 76 of 93 | 0 of 93 |
| OpenAI, original file | 8 of 20 | 0 of 20 |
| False finds, photos and web pages | 0 of 30 | 0 of 30 |
| False finds, other AI models | 1 of 110 | 2 of 110 |

Other pictures give other numbers: that project's own test, on other Nano Banana files,
reports 97 % for originals and 18 % for JPEG 75 (version 0.2). Some of the sets used here were
in its earlier tests.

A first run of the test showed that the search left out a common Google format,
1408 × 768. It was added, and the two picture sets that had shown it were replaced by new
pictures from the same sources. The rules, written down before each run, are in
[results/PROTOCOL.md](results/PROTOCOL.md); every set is in
[results/RESULTS.md](results/RESULTS.md).

## Which models

| Company | Models with the pattern | Evidence |
|---|---|---|
| Google | Nano Banana, Nano Banana 2, Nano Banana Pro | In the test, original files: 39 of 40, 42 of 43 and 119 of 120. Ten more of an unknown Nano Banana version: 9 |
| Google | Imagen 4, Imagen 4 Ultra | In the test, original files: 40 of 40 each |
| Google | Nano Banana 2 Lite | In the test, original files: 25 of 32 |
| Google | Nano Banana 3 | Not in the test. 73 of 80 web pictures seen during development |
| Google | Gemini 2.0 Flash (a pattern of its own) | Not in the test. Development pictures: 99 of 100 original files, 59 as JPEG 75. Not looked for in screenshots and resized crops |
| OpenAI | GPT Image 2 | In the test, original files: 34 of 40 from the web, 0 of 40 from a set of 1024 × 1024 pictures, which have a different pattern |
| OpenAI | GPT Image 2.5 | Not in the test. Development pictures, all 1254 × 1254: 20 of 20 |

Numbers marked as development are in [results/DEVELOPMENT.md](results/DEVELOPMENT.md). Model
names and dates were checked on 2026-12-24 in [Google's
list](https://ai.google.dev/gemini-api/docs/deprecations). Google also sells
`gemini-nano-banana-2.1` (since 2026-10-06), for which no public picture set was found, so
it is not tested. `gemini-2.5-flash-image` will be shut down on 2027-03-15.

## Command line

Python 3.10 or later.

```bash
pip install -r requirements.txt
python detect.py check picture.jpg
python detect.py check -v folder/          # every score, whole folders
python detect.py check --json *.png
python detect.py check --quick folder/     # skip the search for screenshots and resized crops
```

```
picture.jpg: FOUND Google pattern, whole picture (strength 16.5, needed 5.0)
photo.jpg: not found
```

The strength is measured in standard deviations of the noise. `-t` replaces the needed
strength. A check takes under a second when the pattern is seen in the whole picture. When
nothing turns up, the search for screenshots and resized crops takes about 20 seconds in
Python and 5 to 15 seconds in the browser.

Exit codes: `0` nothing found, `1` a file could not be read, `2` Google, `3` OpenAI, `4` a
pattern you made yourself. With several files, the first find counts.

### A pattern of your own

With enough pictures from one model you can look for its pattern, if it leaves one:

```bash
python detect.py build --source mymodel=folder/
```

The pictures must be complete, neither cropped nor captured from a screen. In a try with 40
other Nano Banana Pro pictures, a pattern made from 15 recognised all of them as PNG and 35
as JPEG 75; one made from 50 recognised all of them both ways
([details](results/DEVELOPMENT.md)). `check` then uses the new pattern from `patterns/`.
`gen_reference.py` makes pictures through the Gemini API (needs a paid key).

## How it works

1. The picture is cut into 8 × 8 blocks, as JPEG does. Each frequency value is replaced by
   a score that is large where a faint added signal would show and zero where compression
   has already removed everything. This is what makes JPEG files work.
2. The same scores, averaged over hundreds of pictures from one company, give the pattern:
   what the pictures show cancels out, what they share remains. The pattern stretches with
   the picture, so one square copy is enough for all formats.
3. Scores and pattern are laid over each other at every offset. A match gives one sharp
   peak. Tried are the whole picture (also turned, mirrored and inside plain borders),
   then unscaled crops of the sizes these models make, then about 4,000 combinations of
   scale and format, for screenshots and resized crops.
4. The needed strengths were set on pictures without a pattern, then fixed, then tested.

`pattern_detector/` is the Python version and `docs/` is the page. The automated tests
check that both get the same strengths. For crops and screenshots the page stops at the
first match, so it can show a lower strength than Python for the same answer. The kernel of
the page is `wasm/kernel.ts`.

## Where this comes from

- **December 2025:** [reverse-SynthID](https://github.com/aloshdenny/reverse-SynthID)
  showed that averaging Gemini pictures brings out a fixed pattern.
- **16 May 2026:** this project started with that idea and three templates made from 12 to
  14 pictures each, with a page that runs in the browser. Later tests showed that the
  templates recognised only the pictures they were made from: 0 of 33 new AI pictures were
  found. The README said so from July; the page kept saying the opposite until version 2.
- **16 December 2026:** Arthur Warlop published
  [SynthID-AI-Watermark-Detector](https://github.com/ArthurWarlop/SynthID-AI-Watermark-Detector),
  with patterns from public datasets that recognise new pictures.
- **24 December 2026:** version 2 of this project, a new program. Its patterns are averages
  over public datasets, partly the same ones. It contains no code and no pattern files from
  the other two projects.

The pictures behind the patterns and the test, with licences:
[results/DATASETS.md](results/DATASETS.md). `tools/build_patterns.py` makes the patterns
again from them.

## Limits

- Crops and screenshots are found less often. At least half of the original must be visible,
  and it must fill at least a fifth of the picture.
- Pictures in unusual formats are found when they are complete, but mostly not after a
  resized crop or a screenshot: that search knows ten common formats.
- Each side needs at least 128 pixels. Small pictures and strong compression lose the
  pattern first.
- The patterns belong to the models of 2026. A new model may leave a different one.
- Do not use this as the only proof of anything, in court, in the news or in moderation.

## Official checks

They read the watermark itself, so their answer counts for more. The picture is uploaded.

- Google: ask in the Gemini app whether a picture was made with Google AI, or use the
  [SynthID Detector](https://synthid.com)
- OpenAI: [Verify](https://openai.com/verify). OpenAI says that a negative answer there is
  not conclusive either ([announcement](https://openai.com/index/advancing-content-provenance)).

## The other detector: `ai_detector/`

A separate experiment that asks "does this look AI-generated?" with CLIP features. It needs
no pattern, runs only in Python and was tested with pictures from Google and OpenAI models
only. See [ai_detector/README.md](ai_detector/README.md).

## Files

- `detect.py`: command line
- `pattern_detector/`: the detector in Python
- `docs/`: the page (GitHub Pages), the patterns and the needed strengths
- `wasm/`: source of `docs/kernel.wasm` and how to build it
- `tools/`: building patterns, setting the needed strengths, the test, the comparison
- `results/`: protocol, datasets, all test results, development measurements
- `tests/`: automated tests, `python -m pytest`
- `gen_reference.py`: makes reference pictures through the Gemini API

MIT licence, see [LICENSE](LICENSE).
