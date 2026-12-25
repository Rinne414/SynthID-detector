# Test results

Scored 2026-12-26 as laid down in [PROTOCOL.md](PROTOCOL.md). Made by `tools/report.py`; in brackets: count and 95 % interval.

## Pattern found, by company

|  | google | openai | gpt image 1, 1.5 |
|---|---|---|---|
| original | 96.6% (314/325, 94.0-98.1) | 85.0% (34/40, 70.9-92.9) | 89.2% (107/120, 82.3-93.6) |
| jpeg75 | 93.5% (304/325, 90.3-95.7) | 85.0% (34/40, 70.9-92.9) | 89.2% (107/120, 82.3-93.6) |
| jpeg50 | 84.9% (276/325, 80.6-88.4) | 80.0% (32/40, 65.2-89.5) | 89.2% (107/120, 82.3-93.6) |
| share | 92.6% (301/325, 89.2-95.0) | 85.0% (34/40, 70.9-92.9) | 89.2% (107/120, 82.3-93.6) |
| crop_jpeg75 | 77.5% (252/325, 72.7-81.7) | 70.0% (28/40, 54.6-81.9) | 86.7% (104/120, 79.4-91.6) |
| shot_jpeg85 | 84.9% (276/325, 80.6-88.4) | 77.5% (31/40, 62.5-87.7) | 0.0% (0/120, 0.0-3.1) |

## False finds in pictures without a pattern

|  | photos | other AI | web pages |
|---|---|---|---|
| original | 0.7% (2/300, 0.2-2.4) | 0.8% (2/250, 0.2-2.9) | 0.0% (0/25, 0.0-13.3) |
| jpeg75 | 0.0% (0/30, 0.0-11.4) | 3.3% (1/30, 0.6-16.7) | 0.0% (0/5, 0.0-43.4) |
| jpeg50 | 0.0% (0/30, 0.0-11.4) | 3.3% (1/30, 0.6-16.7) | 0.0% (0/5, 0.0-43.4) |
| share | 0.0% (0/30, 0.0-11.4) | 0.0% (0/30, 0.0-11.4) | 0.0% (0/5, 0.0-43.4) |
| crop_jpeg75 | 0.0% (0/30, 0.0-11.4) | 0.0% (0/30, 0.0-11.4) | 0.0% (0/5, 0.0-43.4) |
| shot_jpeg85 | 0.0% (0/30, 0.0-11.4) | 0.0% (0/30, 0.0-11.4) | 0.0% (0/5, 0.0-43.4) |

All edits together: photos 0.0% (0/150, 0.0-2.5); other AI 1.3% (2/150, 0.4-4.7); web pages 0.0% (0/25, 0.0-13.3).

## Wrong company named

In 6 of 2,910 checks of pictures with a pattern:

| Set | Picture | Named | Edits |
|---|---|---|---|
| bench/Imagen-4.0 | `6527ea7a943163e7` | openai | jpeg50 |
| own-gpt | `de2608abb88691ee` | google | original, jpeg75, jpeg50, share, shot_jpeg85 |

## Every set

Pictures found / pictures tested. For sets without a pattern these are false finds.

| Set | Truth | original | jpeg75 | jpeg50 | share | crop_jpeg75 | shot_jpeg85 |
|---|---|---|---|---|---|---|---|
| bench/nano-banana-2.0 | google | 40/40 | 35/40 | 33/40 | 39/40 | 30/40 | 35/40 |
| bench/nano-banana-pro | google | 39/40 | 39/40 | 38/40 | 39/40 | 37/40 | 39/40 |
| bench/Imagen-4.0 | google | 40/40 | 40/40 | 34/40 | 39/40 | 33/40 | 37/40 |
| bench/Imagen-4.0-Ultra | google | 40/40 | 38/40 | 34/40 | 40/40 | 32/40 | 34/40 |
| kaupane-b | google | 40/40 | 40/40 | 39/40 | 40/40 | 39/40 | 40/40 |
| exdysa | google | 40/40 | 40/40 | 39/40 | 40/40 | 38/40 | 40/40 |
| saunak-b | google | 39/40 | 38/40 | 31/40 | 32/40 | 25/40 | 28/40 |
| own-banana | google | 9/10 | 9/10 | 9/10 | 9/10 | 8/10 | 8/10 |
| own-nb2 | google | 2/3 | 2/3 | 2/3 | 2/3 | 0/3 | 1/3 |
| own-nb2lite | google | 25/32 | 23/32 | 17/32 | 21/32 | 10/32 | 14/32 |
| own-gpt | openai | 34/40 | 34/40 | 32/40 | 34/40 | 28/40 | 31/40 |
| weathon-gpt15 | openai-1.5 | 39/40 | 39/40 | 39/40 | 39/40 | 36/40 | 0/40 |
| tungtom-gpt1 | openai-1 | 40/40 | 40/40 | 40/40 | 40/40 | 40/40 | 0/40 |
| mega-gpt1 | openai-1 | 28/40 | 28/40 | 28/40 | 28/40 | 28/40 | 0/40 |
| bench/FLUX.2-pro | none | 0/25 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| bench/FLUX.2_max | none | 0/25 | 0/3 | 1/3 | 0/3 | 0/3 | 0/3 |
| bench/Seedream-4.5 | none | 0/25 | 1/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| bench/Seedream-5.0 | none | 1/25 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| bench/HunyuanImage-3.0 | none | 0/25 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| bench/GLM-Image | none | 0/25 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| bench/kling_v2_1 | none | 0/25 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| bench/Qwen-Image-2.0-pro | none | 0/25 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| jorge-dalle3 | none | 1/25 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| midjourney-b | none | 0/25 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| div2k | none | 1/150 | 0/15 | 0/15 | 0/15 | 0/15 | 0/15 |
| own-real | none | 1/150 | 0/15 | 0/15 | 0/15 | 0/15 | 0/15 |
| web-pages-b | none | 0/25 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |

## Looked at before, so not a test

`viralio-nb3`: during development. `yufan-gpt2`: other pictures of the same dataset are in the pattern. The other two: in the first test, which led to a change (see the protocol); their scores are from before the change.

|  | kaupane | saunak | viralio-nb3 | yufan-gpt2 |
|---|---|---|---|---|
| original | 100.0% (40/40, 91.2-100.0) | 87.5% (35/40, 73.9-94.5) | 91.2% (73/80, 83.0-95.7) | 82.5% (33/40, 68.0-91.3) |
| jpeg75 | 100.0% (40/40, 91.2-100.0) | 72.5% (29/40, 57.2-83.9) | 85.0% (68/80, 75.6-91.2) | 82.5% (33/40, 68.0-91.3) |
| jpeg50 | 97.5% (39/40, 87.1-99.6) | 52.5% (21/40, 37.5-67.1) | 67.5% (54/80, 56.6-76.8) | 77.5% (31/40, 62.5-87.7) |
| share | 100.0% (40/40, 91.2-100.0) | 55.0% (22/40, 39.8-69.3) | 67.5% (54/80, 56.6-76.8) | 80.0% (32/40, 65.2-89.5) |
| crop_jpeg75 | 92.5% (37/40, 80.1-97.4) | 0.0% (0/40, 0.0-8.8) | 26.2% (21/80, 17.9-36.8) | 82.5% (33/40, 68.0-91.3) |
| shot_jpeg85 | 22.5% (9/40, 12.3-37.5) | 0.0% (0/40, 0.0-8.8) | 67.5% (54/80, 56.6-76.8) | 0.0% (0/40, 0.0-8.8) |

## Side by side with ArthurWarlop's detector

Same pictures, same edits. Found means the right company was named; for pictures without a pattern, that any was named.

| Pictures | Edit | This version | ArthurWarlop v0.3 |
|---|---|---|---|
| google | original | 94.6% (88/93, 88.0-97.7) | 77.4% (72/93, 67.9-84.7) |
| google | jpeg75 | 90.3% (84/93, 82.6-94.8) | 52.7% (49/93, 42.6-62.5) |
| google | share | 89.2% (83/93, 81.3-94.1) | 7.5% (7/93, 3.7-14.7) |
| google | shot_jpeg85 | 81.7% (76/93, 72.7-88.3) | 0.0% (0/93, 0.0-4.0) |
| openai | original | 80.0% (8/10, 49.0-94.3) | 0.0% (0/10, 0.0-27.8) |
| openai | jpeg75 | 80.0% (8/10, 49.0-94.3) | 0.0% (0/10, 0.0-27.8) |
| openai | share | 80.0% (8/10, 49.0-94.3) | 0.0% (0/10, 0.0-27.8) |
| openai | shot_jpeg85 | 80.0% (8/10, 49.0-94.3) | 0.0% (0/10, 0.0-27.8) |
| photos | original | 0.0% (0/20, 0.0-16.1) | 0.0% (0/20, 0.0-16.1) |
| other AI | original | 1.1% (1/90, 0.2-6.0) | 2.2% (2/90, 0.6-7.7) |
| web pages | original | 0.0% (0/10, 0.0-27.8) | 0.0% (0/10, 0.0-27.8) |

## The edits

- `original`: the file as published in the dataset
- `jpeg95`: saved again as JPEG 95 (also 85, 75, 50), 4:2:0 chroma
- `webp80`: saved again as lossy WebP, quality 80
- `half`: reduced to half the width and height, PNG
- `share`: resized so the longer side is 0.5-1.0 of the original, then JPEG 80-90
- `crop`: a random part that keeps 60-95 % of each side, PNG
- `crop_jpeg75`: the same kind of crop, then JPEG 75
- `crop_share`: a crop keeping 75-95 % of each side, resized by 0.6-1.2, JPEG 80-90
- `shot`: shown at 0.6-1.4 times its size inside an app window, captured as PNG
- `shot_jpeg85`: the same kind of capture, then JPEG 85
