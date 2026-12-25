# Pictures used

None of these pictures are in this repository. The patterns are averages over hundreds of
pictures and contain no picture content. All datasets are on Hugging Face; the revision is
the one that was downloaded in December 2026.

## Building the patterns

| Pattern | Pictures | Dataset | Revision | Licence |
|---|---|---|---|---|
| `google` | 900 Nano Banana, 900 Nano Banana 2, 900 Nano Banana Pro | [lioooox/T2I-CoReBench-Images](https://huggingface.co/datasets/lioooox/T2I-CoReBench-Images) | `2350e0f6` | Apache-2.0 |
| `google-2024` | 899 Gemini 2.0 Flash | the same | `2350e0f6` | Apache-2.0 |
| `openai` | 354 gpt-image-2 | [bigdatamark/synthid-research](https://huggingface.co/datasets/bigdatamark/synthid-research) | `af707a1b` | CC-BY-4.0 |
| `openai-2-early`, kind 1 | 539 gpt-image-2 | [Qwen/Qwen-Image-Bench](https://huggingface.co/datasets/Qwen/Qwen-Image-Bench) | `d2493deb` | Apache-2.0 |
| `openai-2-early`, kind 2 | 356 GPT Image 2 | [yufan/image_style_transfer_GPTImage2](https://huggingface.co/datasets/yufan/image_style_transfer_GPTImage2) | `c469c293` | Apache-2.0 |
| `openai-1.5` | 351 GPT-Image-1.5 | lioooox/T2I-CoReBench-Images | `2350e0f6` | Apache-2.0 |
| `openai-1`, 1024 × 1024 | 83 GPT-Image-1 | Qwen/Qwen-Image-Bench | `d2493deb` | Apache-2.0 |
| `openai-1`, 1024 × 1536 | 161 GPT-4o | lioooox/T2I-CoReBench-Images | `2350e0f6` | Apache-2.0 |
| `openai-1`, 1536 × 1024 | 52 GPT-4o | the same | `2350e0f6` | Apache-2.0 |

`python tools/build_patterns.py` repeats this. Every eighth picture of each source was left
out and used for development instead.

## Development

Looked at many times while the method was being worked out, so no result from them counts
as a test: the left-out pictures above, the Imagen 4 pictures of T2I-CoReBench-Images,
Gemini 3.1 Flash Image pictures of synthid-research, and

| Dataset | Revision | Licence |
|---|---|---|
| [Goku-OpenLab/nano-banana-pro-prompts-datasets](https://huggingface.co/datasets/Goku-OpenLab/nano-banana-pro-prompts-datasets) | `e1ae20e6` | CC-BY-4.0 |
| [Goku-OpenLab/gpt-image-2-prompts-datasets](https://huggingface.co/datasets/Goku-OpenLab/gpt-image-2-prompts-datasets) | `5d347be7` | CC-BY-4.0 |
| [viralio/nano-banana-3-prompts](https://huggingface.co/datasets/viralio/nano-banana-3-prompts) | `3e927dc2` | CC-BY-4.0 |

## Setting the thresholds ("design" sets)

Pictures without a pattern. The names are those in `tools/sets.py`.

| Set | Dataset | Revision | Licence |
|---|---|---|---|
| `pexels` (photos) | [ujin-song/pexels-image-60k](https://huggingface.co/datasets/ujin-song/pexels-image-60k) | `714c2603` | MIT |
| `web-pages-a` (screenshots, one half) | [Zexanima/website_screenshots_image_dataset](https://huggingface.co/datasets/Zexanima/website_screenshots_image_dataset) | `61adb4bc` | MIT |
| `midjourney-a` | [ehristoforu/midjourney-images](https://huggingface.co/datasets/ehristoforu/midjourney-images) | `ae572582` | MIT |
| `flux2-a`, `qwen-image-a` | bigdatamark/synthid-research | `af707a1b` | CC-BY-4.0 |
| `flux2-dev-a`, `seedream-a`, `gpt15-a` | lioooox/T2I-CoReBench-Images | `2350e0f6` | Apache-2.0 |
| `flickr-a` (2,000 camera photos, 2014 or older) | [common-canvas/commoncatalog-cc-by](https://huggingface.co/datasets/common-canvas/commoncatalog-cc-by), fetched with `tools/fetch_photos.py design 2000` | `80f50fe4` | CC-BY-4.0 |
| `bench/FLUX.2-pro` and seven other AI models, first 25 pictures of each | Qwen/Qwen-Image-Bench | `d2493deb` | Apache-2.0 |
| `jorge-dalle3` (DALL-E 3) | [jorgemunozl/gptImagesRandomTopics](https://huggingface.co/datasets/jorgemunozl/gptImagesRandomTopics) | `aaa5cf83` | Apache-2.0 |
| `midjourney-b` | [saq1b/midjourney-v6.1](https://huggingface.co/datasets/saq1b/midjourney-v6.1) | `97a3ff2a` | MIT |
| `div2k` (photos) | [yangtao9009/DIV2K](https://huggingface.co/datasets/yangtao9009/DIV2K) | `2b92266e` | Apache-2.0 on the copy; the original is for research |
| `web-pages-b` (screenshots, other half) | Zexanima/website_screenshots_image_dataset | `61adb4bc` | MIT |
| `own-real` (photos) | the maintainer's own collection of web photos | | not published |

The last six rows were in the test of version 2.1 and moved here when its false finds were known.

`gpt15-a` counts for the three older patterns only: GPT Image 1.5 has one of the added ones.

## The test

The sets without a pattern (`more/*`, `flickr-b`, `web-pages-c`) were not scored before the
patterns, thresholds and [the protocol](PROTOCOL.md) were final. The others are those of the test of
version 2.1 and were new then.

| Set | Dataset | Revision | Licence |
|---|---|---|---|
| `bench/*` (four Google models) and `more/*` (eight other AI models, pictures not used above) | Qwen/Qwen-Image-Bench | `d2493deb` | Apache-2.0 |
| `weathon-gpt15` (GPT Image 1.5) | [weathon/aas_benchmark_gpt-gpt-image-1.5](https://huggingface.co/datasets/weathon/aas_benchmark_gpt-gpt-image-1.5) | `b5b2966e` | none stated; only measured |
| `tungtom-gpt1` (GPT Image 1) | [Tungtom2004/Output_dataset_gptImage1](https://huggingface.co/datasets/Tungtom2004/Output_dataset_gptImage1) | `ef327a0e` | none stated; only measured |
| `mega-gpt1` (GPT Image 1) | [a3xrfgb/gpt-image-mega-4k](https://huggingface.co/datasets/a3xrfgb/gpt-image-mega-4k) | `693eb61d` | CC-BY-4.0 |
| `saunak-b` (Nano Banana) | [SaunakSS/nano-banana-synthetic-images-1500](https://huggingface.co/datasets/SaunakSS/nano-banana-synthetic-images-1500) | `ad3a8487` | CC-BY-4.0 |
| `exdysa` (Nano Banana Pro) | [exdysa/nano-banana-pro-generated-1k-clone](https://huggingface.co/datasets/exdysa/nano-banana-pro-generated-1k-clone) | `139b0c85` | MIT |
| `kaupane-b` (Nano Banana Pro) | [kaupane/nano-banana-pro-gen](https://huggingface.co/datasets/kaupane/nano-banana-pro-gen) | `5c61390a` | none stated; only measured |
| `flickr-b` (3,000 camera photos, 3 of them repeats, 2014 or older, by other photographers than `flickr-a`) | common-canvas/commoncatalog-cc-by, fetched with `tools/fetch_photos.py test 3000` | `80f50fe4` | CC-BY-4.0 |
| `more/midjourney` | saq1b/midjourney-v6.1, pictures not used above | `97a3ff2a` | MIT |
| `web-pages-c` (screenshots, not used above) | Zexanima/website_screenshots_image_dataset | `61adb4bc` | MIT |
| `own-*` | the maintainer's own collection: pictures from known models | | not published |

## Looked at before, so not a test

Reported apart in [RESULTS.md](RESULTS.md).

| Set | Dataset | Revision | Licence |
|---|---|---|---|
| `yufan-gpt2` (GPT Image 2, other pictures than in the pattern) | yufan/image_style_transfer_GPTImage2 | `c469c293` | Apache-2.0 |
| `saunak`, `kaupane` (Nano Banana, Nano Banana Pro) | the first 40 pictures of the sources of `saunak-b` and `kaupane-b` | see above | see above |
