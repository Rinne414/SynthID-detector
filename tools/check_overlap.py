"""Look for test pictures that were also used to build a pattern or set a threshold.

    python tools/check_overlap.py

Compares file hashes and a small fingerprint of the picture itself, which also catches
the same picture saved again. Prints every pair; the last line is the count.
"""

import io
import sys
from concurrent.futures import ThreadPoolExecutor
from itertools import batched, chain
from pathlib import Path

import numpy as np
from PIL import Image

sys.path[:0] = [str(Path(__file__).resolve().parent.parent), str(Path(__file__).parent)]

import build_patterns  # noqa: E402
import sets  # noqa: E402

PICTURES = 250  # looked at per set; at least as many as the test uses
GRID = 16
THREADS = 4
SAME_BITS = 14  # of 256; unrelated pictures differ in about 128


def fingerprint(blob):
    """Which of two neighbouring cells of a tiny grey copy is brighter, as 256 bits."""
    im = Image.open(io.BytesIO(blob))
    im.draft("L", (256, 256))
    small = im.convert("L").resize((GRID + 1, GRID), Image.Resampling.BOX)
    grey = np.asarray(small, np.int16)
    return grey[:, 1:] > grey[:, :-1]


def described(items):
    """([(label, file hash)], fingerprints as one array)"""

    def one(item):
        label, blob = item
        try:
            return (label, sets.content_key(blob)), fingerprint(blob).ravel()
        except OSError as error:  # damaged files are not used anywhere
            print("unreadable:", label, error, file=sys.stderr)
            return None

    names, prints = [], []
    with ThreadPoolExecutor(THREADS) as pool:
        for some in batched(items, 16):  # not all files in memory at once
            for name, bits in filter(None, pool.map(one, some)):
                names.append(name)
                prints.append(bits)
    return names, np.array(prints)


def used_for_building():
    for source, (_, where) in build_patterns.SOURCES.items():
        for path in build_patterns.chosen(where):
            yield f"{source}: {path.name}", path.read_bytes()


def of_split(split):
    for image_set in sets.SETS:
        if image_set.split == split:
            for _, name, blob in sets.images(image_set, PICTURES):
                yield f"{image_set.name}: {name}", blob


def main():
    known, known_bits = described(chain(used_for_building(), of_split("design")))
    tested, tested_bits = described(of_split("test"))
    print(f"{len(known)} pictures used for building, {len(tested)} for testing")
    by_hash = {key: label for label, key in known}
    pairs = 0
    for (label, key), bits in zip(tested, tested_bits, strict=True):
        differ = (known_bits != bits).sum(1)
        nearest = int(differ.argmin())
        if key in by_hash:
            pairs += 1
            print("same file   ", label, "=", by_hash[key])
        elif differ[nearest] <= SAME_BITS:
            pairs += 1
            print(f"same picture ({differ[nearest]:2})", label, "~", known[nearest][0])
    print(f"{pairs} test pictures were also used for building")


if __name__ == "__main__":
    main()
