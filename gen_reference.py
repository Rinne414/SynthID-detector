"""
Make pictures through the Gemini API, for `detect.py build` or for a test of your own.

Requires GOOGLE_API_KEY environment variable.

Usage:
    python gen_reference.py --model gemini-nano-banana-2.1 --outdir test_images/api/nb21 --count 16
    python gen_reference.py --model gemini-3.1-flash-image --outdir test_images/api/nb2 --count 4 --offset 16
"""

import argparse
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
MAX_RETRIES = 3
RETRY_WAIT_SECONDS = 15
SECONDS_BETWEEN_CALLS = 2

# Diverse content, so that the fixed pattern survives averaging and the content cancels out.
PROMPTS = [
    "A misty mountain landscape at sunrise, photorealistic",
    "Close-up portrait of an elderly fisherman with weathered skin",
    "A bustling night market in Taipei with neon signs",
    "Macro photograph of a dewdrop on a spider web",
    "A golden retriever running on a beach at sunset",
    "Modern minimalist kitchen interior with marble counters",
    "Aerial view of terraced rice fields in Bali",
    "A steaming bowl of ramen with soft-boiled egg, food photography",
    "Ancient stone bridge over a forest stream in autumn",
    "A vintage red bicycle leaning against a brick wall",
    "Underwater coral reef scene with tropical fish",
    "Snow-covered pine forest under northern lights",
    "A street musician playing violin in a European alley",
    "Desert sand dunes with dramatic shadows at dusk",
    "A cozy library with floor-to-ceiling bookshelves",
    "Hot air balloons floating over Cappadocia at dawn",
    "A chef plating a gourmet dessert in a restaurant kitchen",
    "Wild horses galloping across an open prairie",
    "A rainy city street reflected in puddles at night",
    "Cherry blossom trees along a riverside walking path",
    "An old lighthouse on a rocky cliff during a storm",
    "A farmers market stall with colorful fresh vegetables",
    "Astronaut floating inside a space station, cinematic",
    "A traditional Japanese garden with koi pond and maple trees",
]


def generate_image(api_key: str, model: str, prompt: str) -> bytes:
    """Call generateContent and return decoded image bytes."""
    url = f"{API_BASE}/{model}:generateContent"
    body = json.dumps(
        {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseModalities": ["TEXT", "IMAGE"]},
        }
    ).encode()
    request = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
    )
    with urllib.request.urlopen(request, timeout=120) as resp:
        data = json.loads(resp.read())

    for candidate in data.get("candidates", []):
        for part in candidate.get("content", {}).get("parts", []):
            inline = part.get("inlineData")
            if inline and inline.get("mimeType", "").startswith("image/"):
                return base64.b64decode(inline["data"])
    raise RuntimeError(f"No image in response: {json.dumps(data)[:500]}")


def generate_with_retry(api_key: str, model: str, prompt: str) -> bytes:
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            return generate_image(api_key, model, prompt)
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="replace")[:300]
            if e.code in (429, 500, 503) and attempt < MAX_RETRIES:
                print(
                    f"  HTTP {e.code}, retry {attempt}/{MAX_RETRIES} in {RETRY_WAIT_SECONDS}s..."
                )
                time.sleep(RETRY_WAIT_SECONDS)
                continue
            raise RuntimeError(f"HTTP {e.code}: {detail}") from e
    raise RuntimeError("unreachable")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Gemini reference images")
    parser.add_argument(
        "--model", required=True, help="e.g. gemini-3.1-flash-lite-image"
    )
    parser.add_argument("--outdir", required=True)
    parser.add_argument("--count", type=int, default=12)
    parser.add_argument(
        "--offset", type=int, default=0, help="Start index into prompt list"
    )
    args = parser.parse_args()

    api_key = os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("ERROR: GOOGLE_API_KEY not set", file=sys.stderr)
        sys.exit(1)

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    short = args.model.replace("gemini-", "").replace(".", "_").replace("-", "_")
    for i in range(args.count):
        prompt = PROMPTS[(args.offset + i) % len(PROMPTS)]
        out_path = outdir / f"{short}_{args.offset + i:03d}.png"
        if out_path.exists():
            print(f"[{i + 1}/{args.count}] exists, skip: {out_path.name}")
            continue
        print(f"[{i + 1}/{args.count}] {prompt[:60]}...")
        image_bytes = generate_with_retry(api_key, args.model, prompt)
        out_path.write_bytes(image_bytes)
        print(f"  saved {out_path} ({len(image_bytes) // 1024}KB)")
        time.sleep(SECONDS_BETWEEN_CALLS)

    print("Done.")


if __name__ == "__main__":
    main()
