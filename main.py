#!/usr/bin/env python3
import hashlib
import os
import shutil
import sys
from pathlib import Path

MAX_BYTES = 1048576
EXPECTED_SIZE = (1024, 1024)
SOURCE_NAME = "artwork.jpg"
OUTPUT_NAME = "entry.png"
SOF_MARKERS = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}


def fail(message):
    print(f"error: {message}", file=sys.stderr)
    sys.exit(1)


def parse_jpeg_dimensions(data):
    if len(data) < 4 or data[0] != 0xFF or data[1] != 0xD8 or data[2] != 0xFF:
        fail("artwork.jpg is not a JPEG: missing SOI/APP0 marker bytes")
    offset = 2
    while offset + 1 < len(data):
        if data[offset] != 0xFF:
            offset += 1
            continue
        marker = data[offset + 1]
        if marker == 0xFF:
            offset += 1
            continue
        if marker == 0x01 or 0xD0 <= marker <= 0xD7:
            offset += 2
            continue
        if offset + 4 > len(data):
            fail("truncated JPEG segment")
        segment_length = int.from_bytes(data[offset + 2:offset + 4], "big")
        if segment_length < 2 or offset + 2 + segment_length > len(data):
            fail("truncated JPEG segment")
        if marker in SOF_MARKERS:
            if segment_length < 8:
                fail("invalid SOF segment length")
            height = int.from_bytes(data[offset + 5:offset + 7], "big")
            width = int.from_bytes(data[offset + 7:offset + 9], "big")
            return width, height
        if marker == 0xDA:
            fail("no SOF marker found before start of scan")
        offset += 2 + segment_length
    fail("no SOF marker found in JPEG")


def main():
    script_dir = Path(__file__).resolve().parent
    source = script_dir / SOURCE_NAME
    if not source.is_file():
        fail(f"source image not found: {source}")

    data = source.read_bytes()
    if len(data) > MAX_BYTES:
        fail(f"artwork.jpg is {len(data)} bytes, exceeding the {MAX_BYTES}-byte limit")

    width, height = parse_jpeg_dimensions(data)
    if (width, height) != EXPECTED_SIZE:
        fail(f"artwork.jpg must be exactly 1024x1024, found {width}x{height}")

    digest = hashlib.sha256(data).hexdigest()

    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output")
    destination = output_dir / OUTPUT_NAME
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
        written = destination.read_bytes()
    except OSError as exc:
        fail(f"could not write {destination}: {exc}")

    written_digest = hashlib.sha256(written).hexdigest()
    if written_digest != digest:
        fail(f"verification failed: {destination} sha256 {written_digest} != source sha256 {digest}")
    print(f"verified: {destination} sha256 {written_digest}")

    print(f"source: {source}")
    print(f"bytes: {len(data)}")
    print(f"sha256: {digest}")
    print(f"output: {destination}")


if __name__ == "__main__":
    main()
