# Measured during development

These are not test results: the pictures were seen while the method was being worked out, or
come from the same source as a pattern. They are here because README mentions them and the
test has no pictures for these cases. Patterns and needed strengths are the final ones.

| Pictures | Original file | JPEG 75 |
|---|---|---|
| 100 Gemini 2.0 Flash pictures of T2I-CoReBench-Images, left out of the pattern | 99 found | 49 found |
| 20 GPT Image 2.5 pictures of synthid-research (10 flare, 10 sunburst), all 1254 × 1254 | 20 found | 20 found |
| 61 early GPT Image 2 pictures of Qwen-Image-Bench, left out of the pattern, all 1024 × 1024 | 59 found | 57 found |
| 44 early GPT Image 2 pictures of yufan/image_style_transfer_GPTImage2, left out, all 1024 × 1024 | 34 found | 34 found |

Measured on 2026-12-26 with version 2.2, without the slow search (`detect.py check --quick`). The 80 Nano
Banana 3 pictures are in [RESULTS.md](RESULTS.md), under "Looked at before".

ArthurWarlop's detector v0.3 on 4 Google pictures: 4 found as published, 4 as screenshots
(scaled to 80 %, thin border) saved as PNG, 0 as the same screenshots saved as JPEG 85.

## A pattern of your own

Patterns made with `detect.py build` from Nano Banana Pro pictures of T2I-CoReBench-Images,
tried on 40 other pictures of the same model and on 20 FLUX pictures. Measured on 2026-12-26,
needed strength 5.8:

| Made from | Nano Banana Pro, PNG | JPEG 75 | FLUX |
|---|---|---|---|
| 15 pictures | 40 of 40 | 35 of 40 | 0 of 20 |
| 50 pictures | 40 of 40 | 40 of 40 | 0 of 20 |
