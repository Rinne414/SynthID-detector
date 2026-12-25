# Test results

Scored 2026-12-26 as laid down in [PROTOCOL.md](PROTOCOL.md). Made by `tools/report.py`; in brackets: count and 95 % interval.

## Pattern found, by company

|  | google | openai | gpt image 1, 1.5 |
|---|---|---|---|
| original | 96.6% (314/325, 94.0-98.1) | 85.0% (34/40, 70.9-92.9) | 89.2% (107/120, 82.3-93.6) |
| jpeg75 | 91.1% (296/325, 87.5-93.7) | 85.0% (34/40, 70.9-92.9) | 89.2% (107/120, 82.3-93.6) |
| jpeg50 | 79.4% (258/325, 74.7-83.4) | 80.0% (32/40, 65.2-89.5) | 89.2% (107/120, 82.3-93.6) |
| share | 90.8% (295/325, 87.1-93.5) | 80.0% (32/40, 65.2-89.5) | 89.2% (107/120, 82.3-93.6) |
| crop_jpeg75 | 68.6% (223/325, 63.4-73.4) | 60.0% (24/40, 44.6-73.7) | 85.0% (102/120, 77.5-90.3) |
| shot_jpeg85 | 82.8% (269/325, 78.3-86.5) | 77.5% (31/40, 62.5-87.7) | 0.0% (0/120, 0.0-3.1) |

## False finds in pictures without a pattern

The first two searches, which every picture goes through:

|  | photos | other AI | web pages |
|---|---|---|---|
| original | 0.0% (0/2997, 0.0-0.1) | 0.0% (0/900, 0.0-0.4) | 0.0% (0/200, 0.0-1.9) |
| jpeg75 | 0.0% (0/200, 0.0-1.9) | 0.0% (0/54, 0.0-6.6) | 0.0% (0/12, 0.0-24.3) |
| jpeg50 | 0.0% (0/200, 0.0-1.9) | 0.0% (0/54, 0.0-6.6) | 0.0% (0/12, 0.0-24.3) |
| share | 0.0% (0/200, 0.0-1.9) | 0.0% (0/54, 0.0-6.6) | 0.0% (0/12, 0.0-24.3) |
| crop_jpeg75 | 0.0% (0/200, 0.0-1.9) | 0.0% (0/54, 0.0-6.6) | 0.0% (0/12, 0.0-24.3) |
| shot_jpeg85 | 0.0% (0/200, 0.0-1.9) | 0.0% (0/54, 0.0-6.6) | 0.0% (0/12, 0.0-24.3) |

All together: photos 0.0% (0/3997, 0.0-0.1); other AI 0.0% (0/1170, 0.0-0.3); web pages 0.0% (0/260, 0.0-1.5).

The slow search for crops and screenshots, on some of these pictures:

|  | photos | other AI | web pages |
|---|---|---|---|
| original | 0.0% (0/300, 0.0-1.3) | 0.0% (0/90, 0.0-4.1) | 0.0% (0/40, 0.0-8.8) |

## Wrong company named

In 5 of 2,910 checks of pictures with a pattern:

| Set | Picture | Named | Edits |
|---|---|---|---|
| own-gpt | `de2608abb88691ee` | google | original, jpeg75, jpeg50, share, shot_jpeg85 |

## Every set

Pictures found / pictures tested. For sets without a pattern these are false finds.

| Set | Truth | original | jpeg75 | jpeg50 | share | crop_jpeg75 | shot_jpeg85 |
|---|---|---|---|---|---|---|---|
| bench/nano-banana-2.0 | google | 40/40 | 35/40 | 31/40 | 38/40 | 27/40 | 34/40 |
| bench/nano-banana-pro | google | 39/40 | 39/40 | 35/40 | 38/40 | 34/40 | 38/40 |
| bench/Imagen-4.0 | google | 40/40 | 37/40 | 32/40 | 39/40 | 29/40 | 33/40 |
| bench/Imagen-4.0-Ultra | google | 40/40 | 37/40 | 33/40 | 38/40 | 26/40 | 34/40 |
| kaupane-b | google | 40/40 | 40/40 | 37/40 | 40/40 | 38/40 | 40/40 |
| exdysa | google | 40/40 | 40/40 | 38/40 | 40/40 | 37/40 | 40/40 |
| saunak-b | google | 39/40 | 36/40 | 29/40 | 32/40 | 18/40 | 27/40 |
| own-banana | google | 9/10 | 9/10 | 8/10 | 9/10 | 8/10 | 8/10 |
| own-nb2 | google | 2/3 | 2/3 | 2/3 | 2/3 | 0/3 | 1/3 |
| own-nb2lite | google | 25/32 | 21/32 | 13/32 | 19/32 | 6/32 | 14/32 |
| own-gpt | openai | 34/40 | 34/40 | 32/40 | 32/40 | 24/40 | 31/40 |
| weathon-gpt15 | openai-1.5 | 39/40 | 39/40 | 39/40 | 39/40 | 34/40 | 0/40 |
| tungtom-gpt1 | openai-1 | 40/40 | 40/40 | 40/40 | 40/40 | 40/40 | 0/40 |
| mega-gpt1 | openai-1 | 28/40 | 28/40 | 28/40 | 28/40 | 28/40 | 0/40 |
| flickr-b | none | 0/2997 | 0/200 | 0/200 | 0/200 | 0/200 | 0/200 |
| web-pages-c | none | 0/200 | 0/12 | 0/12 | 0/12 | 0/12 | 0/12 |
| more/FLUX.2-pro | none | 0/100 | 0/6 | 0/6 | 0/6 | 0/6 | 0/6 |
| more/FLUX.2_max | none | 0/100 | 0/6 | 0/6 | 0/6 | 0/6 | 0/6 |
| more/Seedream-4.5 | none | 0/100 | 0/6 | 0/6 | 0/6 | 0/6 | 0/6 |
| more/Seedream-5.0 | none | 0/100 | 0/6 | 0/6 | 0/6 | 0/6 | 0/6 |
| more/HunyuanImage-3.0 | none | 0/100 | 0/6 | 0/6 | 0/6 | 0/6 | 0/6 |
| more/GLM-Image | none | 0/100 | 0/6 | 0/6 | 0/6 | 0/6 | 0/6 |
| more/kling_v2_1 | none | 0/100 | 0/6 | 0/6 | 0/6 | 0/6 | 0/6 |
| more/Qwen-Image-2.0-pro | none | 0/100 | 0/6 | 0/6 | 0/6 | 0/6 | 0/6 |
| more/midjourney | none | 0/100 | 0/6 | 0/6 | 0/6 | 0/6 | 0/6 |

## Looked at before, so not a test

`viralio-nb3`: during development. `yufan-gpt2`: other pictures of the same dataset are in the pattern. The other two: in the first test, which led to a change of the slow search (see the protocol).

|  | kaupane | saunak | viralio-nb3 | yufan-gpt2 |
|---|---|---|---|---|
| original | 100.0% (40/40, 91.2-100.0) | 75.0% (30/40, 59.8-85.8) | 83.8% (67/80, 74.2-90.3) | 82.5% (33/40, 68.0-91.3) |
| jpeg75 | 100.0% (40/40, 91.2-100.0) | 65.0% (26/40, 49.5-77.9) | 78.8% (63/80, 68.6-86.3) | 82.5% (33/40, 68.0-91.3) |
| jpeg50 | 95.0% (38/40, 83.5-98.6) | 45.0% (18/40, 30.7-60.2) | 62.5% (50/80, 51.5-72.3) | 77.5% (31/40, 62.5-87.7) |
| share | 100.0% (40/40, 91.2-100.0) | 40.0% (16/40, 26.3-55.4) | 63.8% (51/80, 52.8-73.4) | 80.0% (32/40, 65.2-89.5) |
| crop_jpeg75 | 85.0% (34/40, 70.9-92.9) | 0.0% (0/40, 0.0-8.8) | 17.5% (14/80, 10.7-27.3) | 80.0% (32/40, 65.2-89.5) |
| shot_jpeg85 | 95.0% (38/40, 83.5-98.6) | 15.0% (6/40, 7.1-29.1) | 61.2% (49/80, 50.3-71.2) | 0.0% (0/40, 0.0-8.8) |

## Side by side with other detectors

Same pictures, same edits. Found means the right company was named; for pictures without a pattern, that any was named. This version ran its slow search on some of the pictures without a pattern only, see above.

| Pictures | Edit | This version | ai-watermark-addon 0.8.0 |
|---|---|---|---|
| google | original | 96.6% (314/325, 94.0-98.1) | 89.8% (292/325, 86.1-92.7) |
| google | jpeg75 | 91.1% (296/325, 87.5-93.7) | 75.4% (245/325, 70.4-79.8) |
| google | jpeg50 | 79.4% (258/325, 74.7-83.4) | 32.0% (104/325, 27.2-37.3) |
| google | share | 90.8% (295/325, 87.1-93.5) | 56.6% (184/325, 51.2-61.9) |
| google | crop_jpeg75 | 68.6% (223/325, 63.4-73.4) | 2.8% (9/325, 1.5-5.2) |
| google | shot_jpeg85 | 82.8% (269/325, 78.3-86.5) | 0.0% (0/325, 0.0-1.2) |
| openai | original | 85.0% (34/40, 70.9-92.9) | 85.0% (34/40, 70.9-92.9) |
| openai | jpeg75 | 85.0% (34/40, 70.9-92.9) | 85.0% (34/40, 70.9-92.9) |
| openai | jpeg50 | 80.0% (32/40, 65.2-89.5) | 80.0% (32/40, 65.2-89.5) |
| openai | share | 80.0% (32/40, 65.2-89.5) | 77.5% (31/40, 62.5-87.7) |
| openai | crop_jpeg75 | 60.0% (24/40, 44.6-73.7) | 0.0% (0/40, 0.0-8.8) |
| openai | shot_jpeg85 | 77.5% (31/40, 62.5-87.7) | 0.0% (0/40, 0.0-8.8) |
| gpt image 1, 1.5 | original | 89.2% (107/120, 82.3-93.6) | 0.0% (0/120, 0.0-3.1) |
| gpt image 1, 1.5 | jpeg75 | 89.2% (107/120, 82.3-93.6) | 0.0% (0/120, 0.0-3.1) |
| gpt image 1, 1.5 | jpeg50 | 89.2% (107/120, 82.3-93.6) | 0.0% (0/120, 0.0-3.1) |
| gpt image 1, 1.5 | share | 89.2% (107/120, 82.3-93.6) | 0.0% (0/120, 0.0-3.1) |
| gpt image 1, 1.5 | crop_jpeg75 | 85.0% (102/120, 77.5-90.3) | 0.0% (0/120, 0.0-3.1) |
| gpt image 1, 1.5 | shot_jpeg85 | 0.0% (0/120, 0.0-3.1) | 0.0% (0/120, 0.0-3.1) |
| photos | original | 0.0% (0/2997, 0.0-0.1) | 0.0% (0/2997, 0.0-0.1) |
| photos | jpeg75 | 0.0% (0/200, 0.0-1.9) | 0.0% (0/200, 0.0-1.9) |
| photos | jpeg50 | 0.0% (0/200, 0.0-1.9) | 0.0% (0/200, 0.0-1.9) |
| photos | share | 0.0% (0/200, 0.0-1.9) | 0.0% (0/200, 0.0-1.9) |
| photos | crop_jpeg75 | 0.0% (0/200, 0.0-1.9) | 0.0% (0/200, 0.0-1.9) |
| photos | shot_jpeg85 | 0.0% (0/200, 0.0-1.9) | 0.0% (0/200, 0.0-1.9) |
| other AI | original | 0.0% (0/900, 0.0-0.4) | 0.0% (0/900, 0.0-0.4) |
| other AI | jpeg75 | 0.0% (0/54, 0.0-6.6) | 0.0% (0/54, 0.0-6.6) |
| other AI | jpeg50 | 0.0% (0/54, 0.0-6.6) | 0.0% (0/54, 0.0-6.6) |
| other AI | share | 0.0% (0/54, 0.0-6.6) | 0.0% (0/54, 0.0-6.6) |
| other AI | crop_jpeg75 | 0.0% (0/54, 0.0-6.6) | 0.0% (0/54, 0.0-6.6) |
| other AI | shot_jpeg85 | 0.0% (0/54, 0.0-6.6) | 0.0% (0/54, 0.0-6.6) |
| web pages | original | 0.0% (0/200, 0.0-1.9) | 0.0% (0/200, 0.0-1.9) |
| web pages | jpeg75 | 0.0% (0/12, 0.0-24.3) | 0.0% (0/12, 0.0-24.3) |
| web pages | jpeg50 | 0.0% (0/12, 0.0-24.3) | 0.0% (0/12, 0.0-24.3) |
| web pages | share | 0.0% (0/12, 0.0-24.3) | 0.0% (0/12, 0.0-24.3) |
| web pages | crop_jpeg75 | 0.0% (0/12, 0.0-24.3) | 0.0% (0/12, 0.0-24.3) |
| web pages | shot_jpeg85 | 0.0% (0/12, 0.0-24.3) | 0.0% (0/12, 0.0-24.3) |

| Pictures | Edit | This version | ArthurWarlop v0.3 |
|---|---|---|---|
| google | original | 94.6% (88/93, 88.0-97.7) | 77.4% (72/93, 67.9-84.7) |
| google | jpeg75 | 89.2% (83/93, 81.3-94.1) | 52.7% (49/93, 42.6-62.5) |
| google | share | 86.0% (80/93, 77.5-91.6) | 7.5% (7/93, 3.7-14.7) |
| google | shot_jpeg85 | 80.6% (75/93, 71.5-87.4) | 0.0% (0/93, 0.0-4.0) |
| openai | original | 80.0% (8/10, 49.0-94.3) | 0.0% (0/10, 0.0-27.8) |
| openai | jpeg75 | 80.0% (8/10, 49.0-94.3) | 0.0% (0/10, 0.0-27.8) |
| openai | share | 80.0% (8/10, 49.0-94.3) | 0.0% (0/10, 0.0-27.8) |
| openai | shot_jpeg85 | 80.0% (8/10, 49.0-94.3) | 0.0% (0/10, 0.0-27.8) |
| photos | original | 0.0% (0/10, 0.0-27.8) | 0.0% (0/10, 0.0-27.8) |
| other AI | original | 0.0% (0/90, 0.0-4.1) | 0.0% (0/90, 0.0-4.1) |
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
