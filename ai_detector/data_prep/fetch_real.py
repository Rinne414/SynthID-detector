"""Download real photographs from Wikimedia Commons categories (thumbnails ~768px).

Uses the API only for category listing, then constructs thumbnail URLs directly
from the filename MD5 and pulls from the upload.wikimedia.org CDN (high rate
limits) — avoids the strict API rate limit that per-file imageinfo calls hit.
"""

import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://commons.wikimedia.org/w/api.php"
UA = {
    "User-Agent": "synthid-research/1.0 (AI-vs-real detector research; contact peter119lee@github)"
}
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "_data/real")

# (category, subfolder, count) — content-matched to the AI set (portraits/food/etc.)
CATS = [
    ("Portrait_photographs", "portrait", 140),
    ("Quality_images_of_food", "food", 90),
    ("Quality_images_of_flowers", "flowers", 80),
    ("Quality_images_of_landscapes", "landscape", 90),
    ("Quality_images_of_architecture", "architecture", 40),
]


def api_get(params: dict) -> dict:
    url = API + "?" + urllib.parse.urlencode({**params, "format": "json"})
    with urllib.request.urlopen(
        urllib.request.Request(url, headers=UA), timeout=30
    ) as r:
        return json.loads(r.read())


def category_files(cat: str, want: int) -> list[str]:
    titles, cont = [], {}
    while len(titles) < want:
        d = api_get(
            {
                "action": "query",
                "list": "categorymembers",
                "cmtitle": f"Category:{cat}",
                "cmtype": "file",
                "cmlimit": "500",
                **cont,
            }
        )
        titles += [m["title"] for m in d.get("query", {}).get("categorymembers", [])]
        if "continue" in d:
            cont = d["continue"]
        else:
            break
    return titles[:want]


def resolve_thumbs(titles: list[str], width: int = 768) -> dict[str, str]:
    """Batch-resolve thumbnail URLs (<=50 titles per API call) to stay under rate limits."""
    urls: dict[str, str] = {}
    for i in range(0, len(titles), 50):
        batch = titles[i : i + 50]
        d = api_get(
            {
                "action": "query",
                "titles": "|".join(batch),
                "prop": "imageinfo",
                "iiprop": "url|mime",
                "iiurlwidth": str(width),
            }
        )
        for page in d.get("query", {}).get("pages", {}).values():
            for info in page.get("imageinfo", []):
                if info.get("mime", "").startswith("image/") and info.get("thumburl"):
                    urls[page["title"]] = info["thumburl"]
        time.sleep(0.5)
    return urls


def main() -> None:
    total = 0
    for cat, sub, want in CATS:
        folder = OUT / sub
        folder.mkdir(parents=True, exist_ok=True)
        titles = category_files(cat, want)
        thumbs = resolve_thumbs(titles)
        print(f"{cat}: {len(titles)} titles, {len(thumbs)} thumbs -> {folder}")
        got = 0
        for i, title in enumerate(titles):
            out = folder / f"{sub}_{i:03d}.jpg"
            if out.exists():
                got += 1
                continue
            url = thumbs.get(title)
            if not url:
                continue
            for _attempt in range(3):
                try:
                    with urllib.request.urlopen(
                        urllib.request.Request(url, headers=UA), timeout=45
                    ) as r:
                        out.write_bytes(r.read())
                    got += 1
                    break
                except urllib.error.HTTPError as e:
                    if e.code == 429:
                        time.sleep(10)
                        continue
                    break
                except Exception:
                    break
            time.sleep(1.0)
        print(f"  {sub}: {got} images")
        total += got
    print(f"TOTAL real images: {total}")


if __name__ == "__main__":
    main()
