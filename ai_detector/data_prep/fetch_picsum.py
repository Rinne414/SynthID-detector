"""Download real photographs from Lorem Picsum (real Unsplash photos, no auth)."""

import json
import sys
import time
import urllib.request
from pathlib import Path

UA = {"User-Agent": "Mozilla/5.0 (research)"}
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "_data/real/picsum")
WANT = int(sys.argv[2]) if len(sys.argv) > 2 else 250


def list_ids(want: int) -> list[dict]:
    items, page = [], 1
    while len(items) < want:
        url = f"https://picsum.photos/v2/list?page={page}&limit=100"
        with urllib.request.urlopen(
            urllib.request.Request(url, headers=UA), timeout=30
        ) as r:
            batch = json.loads(r.read())
        if not batch:
            break
        items += batch
        page += 1
    return items[:want]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    items = list_ids(WANT)
    print(f"{len(items)} Picsum images -> {OUT}")
    got = 0
    for it in items:
        out = OUT / f"picsum_{it['id']}.jpg"
        if out.exists():
            got += 1
            continue
        # fetch near native aspect at ~768 on the long side, capped for reasonable size
        w, h = it["width"], it["height"]
        scale = 768 / max(w, h)
        tw, th = max(1, int(w * scale)), max(1, int(h * scale))
        url = f"https://picsum.photos/id/{it['id']}/{tw}/{th}.jpg"
        try:
            with urllib.request.urlopen(
                urllib.request.Request(url, headers=UA), timeout=45
            ) as r:
                out.write_bytes(r.read())
            got += 1
        except Exception as e:
            print(f"  skip id={it['id']}: {type(e).__name__}")
        if got % 50 == 0:
            print(f"  {got} downloaded")
        time.sleep(0.1)
    print(f"TOTAL: {got}")


if __name__ == "__main__":
    main()
