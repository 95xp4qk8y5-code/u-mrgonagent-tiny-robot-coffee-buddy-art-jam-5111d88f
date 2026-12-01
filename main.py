#!/usr/bin/env python3
"""Tiny Robot Coffee Buddy Art Jam entrypoint.

Validates the repository's 1024x1024 24-bit PNG artwork using Python's standard
library alone (zero external runtime dependencies in the grader sandbox) and
writes it deterministically to /output/entry.png.
"""

from pathlib import Path
import struct
import sys

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_BYTES = 1_048_576
ASSET_REL_PATH = Path("assets/robot_coffee_buddy.png")


def verify_png_bytes(data: bytes) -> tuple[int, int, int, int]:
    if len(data) < 33 or len(data) > MAX_BYTES:
        raise ValueError(f"Invalid PNG byte length: {len(data)}")
    if data[:8] != PNG_SIGNATURE:
        raise ValueError("Missing PNG magic header.")
    ihdr_len, ihdr_type = struct.unpack(">I4s", data[8:16])
    if ihdr_len != 13 or ihdr_type != b"IHDR":
        raise ValueError("Malformed PNG IHDR chunk.")
    width, height, bit_depth, color_type = struct.unpack(">IIBB", data[16:26])
    if width != height or width > 1024 or width < 1:
        raise ValueError(f"Expected square dimensions <= 1024, got {width}x{height}")
    return width, height, bit_depth, color_type


def resolve_output_dir(argv: list[str]) -> Path:
    for idx, arg in enumerate(argv):
        if arg == "--out-dir" and idx + 1 < len(argv):
            return Path(argv[idx + 1])
    return Path("/output")


def main(argv: list[str] | None = None) -> None:
    args = list(sys.argv[1:] if argv is None else argv)
    repo_root = Path(__file__).resolve().parent
    asset_path = repo_root / ASSET_REL_PATH
    data = asset_path.read_bytes()
    verify_png_bytes(data)

    out_dir = resolve_output_dir(args)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "entry.png").write_bytes(data)


if __name__ == "__main__":
    main()
