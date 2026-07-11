"""Download casual real photos from COCO test2017 (Flickr snapshots — a distinct
pipeline from Picsum/Wikimedia). Uses the tiny image_info zip for the file list."""

import io
import json
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

UA = {"User-Agent": "Mozilla/5.0 (research)"}
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "_data/real/coco")
WANT = int(sys.argv[2]) if len(sys.argv) > 2 else 300


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    print("fetching COCO image_info_test2017.zip ...")
    with urllib.request.urlopen(
        urllib.request.Request(
            "http://images.cocodataset.org/annotations/image_info_test2017.zip",
            headers=UA,
        ),
        timeout=90,
    ) as r:
        zbytes = r.read()
    with zipfile.ZipFile(io.BytesIO(zbytes)) as z:
        name = next(n for n in z.namelist() if n.endswith("image_info_test2017.json"))
        info = json.loads(z.read(name))
    images = info["images"][:WANT]
    print(f"{len(images)} COCO images -> {OUT}")

    got = 0
    for im in images:
        fn = im["file_name"]
        out = OUT / f"coco_{fn}"
        if out.exists():
            got += 1
            continue
        url = im.get("coco_url") or f"http://images.cocodataset.org/test2017/{fn}"
        try:
            with urllib.request.urlopen(
                urllib.request.Request(url, headers=UA), timeout=45
            ) as r:
                out.write_bytes(r.read())
            got += 1
        except Exception as e:
            print(f"  skip {fn}: {type(e).__name__}")
        if got % 50 == 0:
            print(f"  {got} downloaded")
        time.sleep(0.05)
    print(f"TOTAL: {got}")


if __name__ == "__main__":
    main()
