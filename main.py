#!/usr/bin/env python3
"""Tiny Robot Coffee Buddy Art Jam entrypoint.

Validates the repository's 1024x1024 24-bit PNG artwork using Python's standard
library alone (zero external runtime dependencies in the grader sandbox) and
writes it deterministically to /output/entry.png.
"""

from pathlib import Path
import hashlib
import struct
import sys
import zlib

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_BYTES = 1_048_576
EXPECTED_DIM = 1024
EXPECTED_SHA256 = "1f9d34532592ef142bf774648d54f2f65701c5c60c7955291c9c03b4e25359b7"
ASSET_REL_PATH = Path("assets/robot_coffee_buddy.png")


def verify_png_bytes(data: bytes) -> dict[str, int | str]:
    if len(data) < 33 or len(data) > MAX_BYTES:
        raise ValueError(f"Invalid PNG byte length: {len(data)}")
    if data[:8] != PNG_SIGNATURE:
        raise ValueError("Missing PNG magic header.")

    offset = 8
    saw_ihdr = False
    saw_idat = False
    saw_iend = False
    width = height = bit_depth = color_type = 0

    while offset < len(data):
        if offset + 8 > len(data):
            raise ValueError("Truncated PNG chunk header.")
        length, chunk_type = struct.unpack(">I4s", data[offset : offset + 8])
        body_start = offset + 8
        body_end = body_start + length
        crc_end = body_end + 4
        if crc_end > len(data):
            raise ValueError(f"Truncated PNG chunk {chunk_type!r}.")
        chunk_body = data[body_start:body_end]
        (expected_crc,) = struct.unpack(">I", data[body_end:crc_end])
        actual_crc = zlib.crc32(chunk_type + chunk_body) & 0xFFFFFFFF
        if actual_crc != expected_crc:
            raise ValueError(f"CRC mismatch in PNG chunk {chunk_type!r}.")

        if chunk_type == b"IHDR":
            if length != 13 or offset != 8:
                raise ValueError("Malformed PNG IHDR chunk.")
            width, height, bit_depth, color_type = struct.unpack(">IIBB", chunk_body[:10])
            saw_ihdr = True
        elif chunk_type == b"IDAT":
            saw_idat = True
        elif chunk_type == b"IEND":
            if length != 0 or crc_end != len(data):
                raise ValueError("Malformed or non-terminal IEND chunk.")
            saw_iend = True

        offset = crc_end

    if not (saw_ihdr and saw_idat and saw_iend):
        raise ValueError("Incomplete PNG chunk stream.")
    if width != EXPECTED_DIM or height != EXPECTED_DIM:
        raise ValueError(f"Expected {EXPECTED_DIM}x{EXPECTED_DIM}, got {width}x{height}")

    digest = hashlib.sha256(data).hexdigest()
    if digest != EXPECTED_SHA256:
        raise ValueError(f"Asset SHA-256 mismatch: {digest}")

    return {
        "width": width,
        "height": height,
        "bit_depth": bit_depth,
        "color_type": color_type,
        "bytes": len(data),
        "sha256": digest,
    }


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
    info = verify_png_bytes(data)
    if "--audit" in args:
        print(f"Verified PNG: {info}")
        return

    out_dir = resolve_output_dir(args)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "entry.png").write_bytes(data)


if __name__ == "__main__":
    main()
