"""Crawl opennana.com detail pages -> download full-res AI images grouped by model."""

import re
import sys
import time
import urllib.request
from collections import defaultdict
from pathlib import Path

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/126.0"}
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "_data/ai")
CAPS = {
    "ChatGPT": 150,
    "Nano Banana 2": 60,
    "Nano Banana Pro": 60,
    "Grok": 40,
    "Seedance": 40,
}
FOLDER = {
    "ChatGPT": "gpt",
    "Nano Banana 2": "nb2",
    "Nano Banana Pro": "nbp",
    "Grok": "grok",
    "Seedance": "seedance",
}

MODEL_RE = re.compile(
    r"\|\s*(ChatGPT|Nano Banana Pro|Nano Banana 2|Grok|Seedance[^|<]*?)\s*(?:AI)?提示词"
)
OG_RE = re.compile(
    r'og:image"\s+content="(https://img\.opennana\.com/prompts/assets/[^"]+)"'
)


def fetch(url: str) -> str:
    with urllib.request.urlopen(
        urllib.request.Request(url, headers=UA), timeout=30
    ) as r:
        return r.read().decode("utf-8", errors="replace")


def main() -> None:
    sm = fetch("https://opennana.com/sitemap.xml")
    urls = re.findall(
        r"<loc>(https://opennana\.com/awesome-prompt-gallery/[^<]+)</loc>", sm
    )
    print(f"{len(urls)} detail pages")
    counts: dict[str, int] = defaultdict(int)
    for url in urls:
        if all(counts[m] >= CAPS[m] for m in CAPS):
            break
        try:
            html = fetch(url)
        except Exception:
            continue
        title = re.search(r"<title>([^<]*)</title>", html)
        m = MODEL_RE.search(title.group(1) if title else "")
        if not m:
            continue
        raw = m.group(1)
        model = (
            "Nano Banana Pro"
            if "Pro" in raw
            else "Nano Banana 2"
            if "Nano Banana 2" in raw
            else "ChatGPT"
            if "ChatGPT" in raw
            else "Grok"
            if "Grok" in raw
            else "Seedance"
            if raw.startswith("Seedance")
            else None
        )
        if not model or counts[model] >= CAPS[model]:
            continue
        og = OG_RE.search(html)  # primary full-res image for this prompt page
        if not og:
            continue
        img_url = og.group(1)
        folder = OUT / FOLDER[model]
        folder.mkdir(parents=True, exist_ok=True)
        out = folder / img_url.rsplit("/", 1)[-1]
        if out.exists():
            continue
        try:
            with urllib.request.urlopen(
                urllib.request.Request(img_url, headers=UA), timeout=45
            ) as r:
                out.write_bytes(r.read())
            counts[model] += 1
        except Exception:
            continue
        if sum(counts.values()) % 25 == 0:
            print("  progress:", dict(counts))
        time.sleep(0.3)
    print("FINAL:", dict(counts))


if __name__ == "__main__":
    main()
