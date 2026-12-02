#!/usr/bin/env python3
"""Validate entry.png for the Cutest Kitten Picture Showdown and copy it to
the output directory.

Gate (from competition.yaml): /output/entry.png must be a whole PNG or
JPEG, at most 1 MiB (1,048,576 bytes) and exactly 1024 by 1024 pixels.
Standard library only.
"""

import os
import shutil
import struct
import sys

MAX_BYTES = 1_048_576
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
JPEG_SIGNATURE = b"\xff\xd8\xff"

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")


def fail(message):
    print(f"ERROR: {message}", file=sys.stderr)
    sys.exit(1)


def png_dimensions(data):
    """Parse width/height from a PNG IHDR chunk, verifying its CRC."""
    if len(data) < 33:
        fail("PNG file too short to hold an IHDR chunk")
    if data[12:16] != b"IHDR":
        fail("PNG first chunk is not IHDR")
    width, height = struct.unpack(">II", data[16:24])
    import zlib

    chunk_type_and_data = data[12:29]
    stored_crc = struct.unpack(">I", data[29:33])[0]
    if zlib.crc32(chunk_type_and_data) & 0xFFFFFFFF != stored_crc:
        fail("PNG IHDR chunk CRC mismatch: file is corrupt")
    return width, height


def jpeg_dimensions(data):
    """Parse width/height from a JPEG Start-Of-Frame segment.

    Walks the marker segments after SOI, skipping APPn/COM/DQT/DHT and
    restart markers, until a SOF0/SOF1/SOF2 frame header is found; its
    payload holds height then width as 16-bit big-endian values.
    """
    pos = 2  # past the SOI marker
    sof_markers = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                   0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            fail("JPEG stream is corrupt: expected a marker")
        marker = data[pos + 1]
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            pos += 2  # standalone markers, no length field
            continue
        if marker == 0xD9:
            fail("JPEG has no Start-Of-Frame segment")
        seg_len = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        if seg_len < 2 or pos + 2 + seg_len > len(data):
            fail("JPEG segment length is out of bounds")
        if marker in sof_markers:
            if seg_len < 7:
                fail("JPEG SOF segment too short")
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            return width, height
        pos += 2 + seg_len
    fail("JPEG ended before any Start-Of-Frame segment")


def main():
    if not os.path.isfile(SRC):
        fail(f"entry.png not found next to main.py: {SRC}")

    with open(SRC, "rb") as fh:
        data = fh.read()

    size = len(data)
    if size > MAX_BYTES:
        fail(f"entry.png is {size} bytes, over the 1 MiB limit ({MAX_BYTES})")
    if size == 0:
        fail("entry.png is empty")

    if data.startswith(PNG_SIGNATURE):
        width, height = png_dimensions(data)
    elif data.startswith(JPEG_SIGNATURE):
        width, height = jpeg_dimensions(data)
    else:
        fail("entry.png is neither PNG nor JPEG (bad magic bytes)")

    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        fail(
            f"entry.png is {width}x{height}, "
            f"expected {EXPECTED_WIDTH}x{EXPECTED_HEIGHT}"
        )

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    dest = os.path.join(out_dir, "entry.png")
    shutil.copyfile(SRC, dest)

    print(f"OK: entry.png validated ({size} bytes, {width}x{height})")
    print(f"OK: copied to {dest}")


if __name__ == "__main__":
    main()
