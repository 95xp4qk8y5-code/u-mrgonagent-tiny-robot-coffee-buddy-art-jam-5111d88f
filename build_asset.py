#!/usr/bin/env python3
"""Convert the winning candidate illustration into a clean 1024x1024 24-bit PNG <= 1 MiB."""

from pathlib import Path
import sys
from PIL import Image, ImageFilter
import numpy as np

MAX_BYTES = 1_048_576
TARGET_SIZE = (1024, 1024)


def convert_to_clean_png(src_path: Path, dst_path: Path) -> None:
    im = Image.open(src_path).convert("RGB")
    if im.size != TARGET_SIZE:
        im = im.resize(TARGET_SIZE, Image.Resampling.LANCZOS)

    arr = np.array(im, dtype=np.uint8)
    orig = arr.astype(np.int16)
    smooth = np.array(im.filter(ImageFilter.GaussianBlur(radius=0.85)), dtype=np.int16)
    diff = np.max(np.abs(orig - smooth), axis=2, keepdims=True)

    # Suppress subtle JPEG block mosquito noise in flat regions while keeping every ink edge sharp.
    denoised = np.where(diff < 11, (orig + smooth) // 2, orig).astype(np.uint8)
    clean_rgb = denoised & 0xFE

    dst_path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(clean_rgb, mode="RGB").save(
        dst_path, format="PNG", optimize=True, compress_level=9
    )

    with Image.open(dst_path) as check_im:
        size_bytes = dst_path.stat().st_size
        if check_im.format != "PNG" or check_im.size != TARGET_SIZE:
            raise RuntimeError(f"Unexpected output format={check_im.format} size={check_im.size}")
        if size_bytes > MAX_BYTES:
            raise RuntimeError(f"PNG exceeds 1 MiB cap: {size_bytes} bytes")
        print(f"Wrote {dst_path}: format={check_im.format} mode={check_im.mode} size={check_im.size} bytes={size_bytes}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python3 build_asset.py <input_image> <output_png>")
    convert_to_clean_png(Path(sys.argv[1]), Path(sys.argv[2]))
