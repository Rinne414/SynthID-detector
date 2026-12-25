# Test results

Scored 2026-12-25 as laid down in [PROTOCOL.md](PROTOCOL.md). Made by `tools/report.py`; in brackets: count and 95 % interval.

## Pattern found, by company

|  | google | openai |
|---|---|---|
| original | 95.4% (310/325, 92.5-97.2) | 42.5% (34/80, 32.3-53.4) |
| jpeg75 | 90.8% (295/325, 87.1-93.5) | 42.5% (34/80, 32.3-53.4) |
| jpeg50 | 81.8% (266/325, 77.3-85.7) | 38.8% (31/80, 28.8-49.7) |
| share | 89.5% (291/325, 85.7-92.4) | 43.8% (35/80, 33.4-54.7) |
| crop_jpeg75 | 69.5% (226/325, 64.3-74.3) | 35.0% (28/80, 25.5-45.9) |
| shot_jpeg85 | 65.8% (214/325, 60.5-70.8) | 38.8% (31/80, 28.8-49.7) |

## False finds in pictures without a pattern

|  | photos | other AI | web pages |
|---|---|---|---|
| original | 0.3% (1/300, 0.1-1.9) | 0.4% (1/275, 0.1-2.0) | 0.0% (0/25, 0.0-13.3) |
| jpeg75 | 0.0% (0/30, 0.0-11.4) | 3.0% (1/33, 0.5-15.3) | 0.0% (0/5, 0.0-43.4) |
| jpeg50 | 0.0% (0/30, 0.0-11.4) | 3.0% (1/33, 0.5-15.3) | 0.0% (0/5, 0.0-43.4) |
| share | 0.0% (0/30, 0.0-11.4) | 0.0% (0/33, 0.0-10.4) | 0.0% (0/5, 0.0-43.4) |
| crop_jpeg75 | 0.0% (0/30, 0.0-11.4) | 0.0% (0/33, 0.0-10.4) | 0.0% (0/5, 0.0-43.4) |
| shot_jpeg85 | 0.0% (0/30, 0.0-11.4) | 0.0% (0/33, 0.0-10.4) | 0.0% (0/5, 0.0-43.4) |

All edits together: photos 0.0% (0/150, 0.0-2.5); other AI 1.2% (2/165, 0.3-4.3); web pages 0.0% (0/25, 0.0-13.3).

## Every set

Pictures found / pictures tested. For sets without a pattern these are false finds.

| Set | Truth | original | jpeg75 | jpeg50 | share | crop_jpeg75 | shot_jpeg85 |
|---|---|---|---|---|---|---|---|
| bench/nano-banana-2.0 | google | 40/40 | 35/40 | 33/40 | 39/40 | 31/40 | 35/40 |
| bench/nano-banana-pro | google | 39/40 | 39/40 | 38/40 | 39/40 | 37/40 | 39/40 |
| bench/Imagen-4.0 | google | 40/40 | 40/40 | 34/40 | 39/40 | 33/40 | 37/40 |
| bench/Imagen-4.0-Ultra | google | 40/40 | 38/40 | 34/40 | 40/40 | 32/40 | 34/40 |
| kaupane | google | 40/40 | 40/40 | 39/40 | 40/40 | 37/40 | 9/40 |
| exdysa | google | 40/40 | 40/40 | 39/40 | 40/40 | 38/40 | 40/40 |
| saunak | google | 35/40 | 29/40 | 21/40 | 22/40 | 0/40 | 0/40 |
| own-banana | google | 9/10 | 9/10 | 9/10 | 9/10 | 8/10 | 5/10 |
| own-nb2 | google | 2/3 | 2/3 | 2/3 | 2/3 | 0/3 | 1/3 |
| own-nb2lite | google | 25/32 | 23/32 | 17/32 | 21/32 | 10/32 | 14/32 |
| bench/gpt-image-2 | openai | 0/40 | 0/40 | 0/40 | 1/40 | 0/40 | 0/40 |
| own-gpt | openai | 34/40 | 34/40 | 31/40 | 34/40 | 28/40 | 31/40 |
| bench/FLUX.2-pro | none | 0/25 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| bench/FLUX.2_max | none | 0/25 | 0/3 | 1/3 | 0/3 | 0/3 | 0/3 |
| bench/Seedream-4.5 | none | 0/25 | 1/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| bench/Seedream-5.0 | none | 1/25 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| bench/HunyuanImage-3.0 | none | 0/25 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| bench/GLM-Image | none | 0/25 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| bench/kling_v2_1 | none | 0/25 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| bench/Qwen-Image-2.0-pro | none | 0/25 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| bench/GPT-Image-1 | none | 0/25 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| bench/GPT-Image-1.5 | none | 0/25 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| midjourney-b | none | 0/25 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| div2k | none | 0/150 | 0/15 | 0/15 | 0/15 | 0/15 | 0/15 |
| own-real | none | 1/150 | 0/15 | 0/15 | 0/15 | 0/15 | 0/15 |
| web-pages-b | none | 0/25 | 0/5 | 0/5 | 0/5 | 0/5 | 0/5 |

## Looked at during development, so not a test

|  | viralio-nb3 |
|---|---|
| original | 91.2% (73/80, 83.0-95.7) |
| jpeg75 | 85.0% (68/80, 75.6-91.2) |
| jpeg50 | 67.5% (54/80, 56.6-76.8) |
| share | 67.5% (54/80, 56.6-76.8) |
| crop_jpeg75 | 26.2% (21/80, 17.9-36.8) |
| shot_jpeg85 | 67.5% (54/80, 56.6-76.8) |

## Side by side with ArthurWarlop's detector

Same pictures, same edits. Found means the right company was named; for pictures without a pattern, that any was named.

| Pictures | Edit | This version | ArthurWarlop v0.3 |
|---|---|---|---|
| google | original | 92.5% (86/93, 85.3-96.3) | 75.3% (70/93, 65.6-82.9) |
| google | jpeg75 | 87.1% (81/93, 78.8-92.5) | 50.5% (47/93, 40.6-60.5) |
| google | share | 87.1% (81/93, 78.8-92.5) | 9.7% (9/93, 5.2-17.4) |
| google | shot_jpeg85 | 65.6% (61/93, 55.5-74.5) | 0.0% (0/93, 0.0-4.0) |
| openai | original | 40.0% (8/20, 21.9-61.3) | 0.0% (0/20, 0.0-16.1) |
| openai | jpeg75 | 40.0% (8/20, 21.9-61.3) | 0.0% (0/20, 0.0-16.1) |
| openai | share | 45.0% (9/20, 25.8-65.8) | 0.0% (0/20, 0.0-16.1) |
| openai | shot_jpeg85 | 40.0% (8/20, 21.9-61.3) | 0.0% (0/20, 0.0-16.1) |
| photos | original | 0.0% (0/20, 0.0-16.1) | 0.0% (0/20, 0.0-16.1) |
| other AI | original | 0.9% (1/110, 0.2-5.0) | 1.8% (2/110, 0.5-6.4) |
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
