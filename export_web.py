"""
Export templates/*.npy to the web UI format in docs/.

Each template is transposed to channel-planar (CHW) layout — detector.js
indexes templates as [channel * n + pixel] — quantized to int8 by truncation
(scaled by its max absolute value), gzip-compressed to docs/<name>.bin, and
docs/templates.json records the scale needed by detector.js to dequantize:
float = int8 * scale / 127.

Verified to reproduce the deployed docs/*.bin files byte-for-byte from
templates/*.npy.

Usage:
    python export_web.py
"""

import gzip
import json
from pathlib import Path

import numpy as np

SCRIPT_DIR = Path(__file__).parent
TEMPLATE_DIR = SCRIPT_DIR / "templates"
DOCS_DIR = SCRIPT_DIR / "docs"


def export_template(npy_path: Path) -> dict:
    """Quantize one template to int8, write gzipped .bin, return metadata."""
    template = np.load(npy_path)  # (H, W, 3) float32
    scale = float(np.abs(template).max())
    planar = template.transpose(2, 0, 1)
    quantized = (planar / scale * 127).astype(np.int8)

    out_path = DOCS_DIR / f"{npy_path.stem}.bin"
    out_path.write_bytes(gzip.compress(quantized.tobytes(), mtime=0))
    print(
        f"  {npy_path.stem}: scale={scale:.4f} -> {out_path.name} ({out_path.stat().st_size // 1024}KB)"
    )
    return {"scale": scale, "size": template.shape[0]}


def main() -> None:
    npy_files = sorted(TEMPLATE_DIR.glob("*.npy"))
    if not npy_files:
        raise SystemExit(f"No templates found in {TEMPLATE_DIR}")

    print(f"Exporting {len(npy_files)} templates to {DOCS_DIR}/")
    meta = {f.stem: export_template(f) for f in npy_files}

    meta_path = DOCS_DIR / "templates.json"
    meta_path.write_text(json.dumps(meta))
    print(f"  wrote {meta_path.name}")


if __name__ == "__main__":
    main()
