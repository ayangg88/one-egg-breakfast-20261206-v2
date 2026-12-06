"""Check the breakfast JPEG and deliver its unchanged bytes."""

import os
from pathlib import Path
import sys


def check_jpeg(data):
    if len(data) > 1_048_576:
        raise ValueError("breakfast.jpg exceeds the 1 MiB limit")
    if not data.startswith(b"\xff\xd8"):
        raise ValueError("missing JPEG start marker")
    offset = 2
    dimensions = None
    scanned = False
    in_scan = False
    frame_markers = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                     0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}
    while offset < len(data):
        if in_scan:
            offset = data.find(b"\xff", offset)
            if offset < 0:
                raise ValueError("truncated JPEG scan")
        elif data[offset] != 0xFF:
            raise ValueError("invalid JPEG marker boundary")
        while offset < len(data) and data[offset] == 0xFF:
            offset += 1
        if offset == len(data):
            raise ValueError("incomplete JPEG marker")
        marker = data[offset]
        offset += 1
        if in_scan and (marker == 0 or 0xD0 <= marker <= 0xD7):
            continue
        in_scan = False
        if marker == 0xD9:
            if offset != len(data):
                raise ValueError("extra bytes after JPEG end marker")
            if dimensions != (1024, 1024) or not scanned:
                raise ValueError("JPEG needs a scan and exactly 1024x1024 pixels")
            return
        if marker in {0, 0xD8} or 0xD0 <= marker <= 0xD7:
            raise ValueError("unexpected JPEG marker")
        if marker == 1:
            continue
        if offset + 2 > len(data):
            raise ValueError("missing JPEG segment length")
        length = int.from_bytes(data[offset:offset + 2], "big")
        end = offset + length
        if length < 2 or end > len(data):
            raise ValueError("truncated JPEG segment")
        if marker in frame_markers:
            if length < 8:
                raise ValueError("incomplete JPEG frame header")
            height = int.from_bytes(data[offset + 3:offset + 5], "big")
            width = int.from_bytes(data[offset + 5:offset + 7], "big")
            if (width, height) != (1024, 1024):
                raise ValueError(f"image is {width}x{height}; expected 1024x1024")
            components = data[offset + 7]
            if components == 0 or length != 8 + 3 * components:
                raise ValueError("invalid JPEG frame components")
            dimensions = (width, height)
        if marker == 0xDA:
            if dimensions is None or length < 6:
                raise ValueError("invalid JPEG scan header")
            components = data[offset + 2]
            if components == 0 or length != 6 + 2 * components:
                raise ValueError("invalid JPEG scan components")
            scanned = True
            in_scan = True
        offset = end
    raise ValueError("missing JPEG end marker")


def main():
    try:
        data = Path(__file__).with_name("breakfast.jpg").read_bytes()
        check_jpeg(data)
        output = Path(os.environ.get("MAKEFUN_OUTPUT", "/output/entry.png"))
        output.parent.mkdir(parents=True, exist_ok=True)
        if output.write_bytes(data) != len(data):
            raise OSError("incomplete output write")
        print(f"{output}: {len(data)} bytes, 1024x1024")
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
