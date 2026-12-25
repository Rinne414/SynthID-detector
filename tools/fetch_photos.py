"""Fetch camera photos for the false finds: CC BY pictures from Flickr, 2014 or older.

    python tools/fetch_photos.py design 2000
    python tools/fetch_photos.py test 3000

From https://huggingface.co/datasets/common-canvas/commoncatalog-cc-by, which is part of
YFCC100M. Reads the first 100 rows of some files instead of whole files. Fetch "design"
first: "test" leaves out its photographers. Written to _data/wm/raw/flickr.
"""

import io
import json
import sys
import urllib.parse
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import zip_longest

import pyarrow as pa
import pyarrow.parquet as pq
from sets import DATA

REPO = "common-canvas/commoncatalog-cc-by"
REVISION = "80f50fe4a1ca937f37a11be3f8eee5199d776ff3"
SITE = "https://huggingface.co"
SIZES = ("256-512", "512-768", "768-1024", "1024-2048", "2048-4096")
SHAPES = ("1-1", "13-18", "13-19", "18-13", "19-13", "11-21", "9-7")
FOLDERS = {"design": "0123", "test": "4567"}
ABOUT = ["photoid", "uid", "datetaken", "capturedevice", "licensename"]
LAST_YEAR = 2014
PER_PHOTOGRAPHER = 5


class Remote(io.RawIOBase):
    """A file on a web server, read in pieces."""

    def __init__(self, url, size):
        self.url, self.size, self.at = url, size, 0

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.at

    def seek(self, offset, whence=0):
        self.at = offset + (0, self.at, self.size)[whence]
        return self.at

    def read(self, size=-1):
        end = self.size if size is None or size < 0 else min(self.size, self.at + size)
        if end <= self.at:
            return b""
        ask = urllib.request.Request(
            self.url, headers={"Range": f"bytes={self.at}-{end - 1}"}
        )
        with urllib.request.urlopen(ask, timeout=60) as answer:
            data = answer.read()
        self.at += len(data)
        return data


def files(folder, size):
    """{shape: (path, bytes)} of the first file of every shape."""
    where = urllib.parse.quote(f"{folder}/least_dim_range={size}")
    url = f"{SITE}/api/datasets/{REPO}/tree/{REVISION}/{where}?recursive=true"
    with urllib.request.urlopen(url, timeout=60) as answer:
        found = [x for x in json.load(answer) if x["type"] == "file"]
    first = {}
    for x in found:
        shape = x["path"].split("aspect_ratio_bucket=")[1].split("/")[0]
        first.setdefault(shape, (x["path"], x["size"]))
    return first


def rows(path, size):
    url = f"{SITE}/datasets/{REPO}/resolve/{REVISION}/{urllib.parse.quote(path)}"
    source = pq.ParquetFile(pa.PythonFile(Remote(url, size), mode="r"))
    table = source.read_row_group(0, columns=["jpg", *ABOUT], use_threads=False)
    return [
        row
        for row in table.to_pylist()
        if row["capturedevice"]
        and row["datetaken"]
        and row["datetaken"].year <= LAST_YEAR
    ]


def choose(found, count, known):
    """Up to `count` photos, taking turns between the files."""
    seen, by = set(), Counter()
    for row in (r for turn in zip_longest(*found) for r in turn if r):
        if row["photoid"] in seen or row["uid"] in known:
            continue
        if by[row["uid"]] >= PER_PHOTOGRAPHER or len(seen) >= count:
            continue
        seen.add(row["photoid"])
        by[row["uid"]] += 1
        yield row


def main():
    part, count = sys.argv[1], int(sys.argv[2])
    out = DATA / "flickr" / f"{part}.parquet"
    known = set()
    if part == "test":
        design = pq.read_table(out.with_name("design.parquet"), columns=["uid"])
        known = set(design.column("uid").to_pylist())
    jobs = []
    for i, size in enumerate(SIZES):
        found = files(FOLDERS[part][i % len(FOLDERS[part])], size)
        jobs += [found[s] for s in SHAPES if s in found]

    def fetch(job):
        try:
            return rows(*job)
        except (OSError, pa.ArrowException) as error:
            print("not read:", job[0], error, file=sys.stderr)
            return []

    with ThreadPoolExecutor(4) as pool:
        found = list(pool.map(fetch, jobs))
    chosen = [
        {"image": {"bytes": row["jpg"]}} | {name: row[name] for name in ABOUT}
        for row in choose(found, count, known)
    ]
    out.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pylist(chosen), out, row_group_size=64)
    print(f"{len(chosen)} photos from {len(jobs)} files: {out}")


if __name__ == "__main__":
    main()
