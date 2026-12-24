#!/usr/bin/env python3
"""Encoder for the Rongta F82A portable A4 thermal printer (USB 0fe6:811e, 203 dpi).

Packet layout (little endian):
    A3 1E | brand 1C | 00 | len(data)+5 (u16)
    flags | command (2 bytes) | len(data) (u16) | data
    CRC-32 (u32, start value 0x76953521) over everything from "flags" to the end of data
"""
import struct
import zlib

DPI = 203
MAX_WIDTH = 1648        # dots
MAX_PACKET = 0x1000
CRC_START = 0x76953521

DARKNESS, SPEED, FEED = 0x04, 0x07, 0x08
IMAGE_START, IMAGE_END, IMAGE_DATA = 0x0B, 0x0C, 0x0D


def packet(command, data=b"", flags=0x11):
    body = struct.pack("<BBBH", flags, 0x05, command, len(data)) + data
    return (b"\xa3\x1e\x1c\x00" + struct.pack("<H", len(body)) + body
            + struct.pack("<I", zlib.crc32(body, CRC_START)))


def settings(darkness=8, speed=10):
    return packet(SPEED, bytes([speed])) + packet(DARKNESS, bytes([3, darkness, 8]))


def image(bits, width_bytes):
    """One image: 1 bit per dot, 1 = black, most significant bit on the left."""
    if width_bytes * 8 > MAX_WIDTH or not bits or len(bits) % width_bytes:
        raise ValueError("bad image size")
    rows_per_packet = (MAX_PACKET - 11 - 4 - 10 - 7) // width_bytes
    step = rows_per_packet * width_bytes
    out = [packet(IMAGE_START)]
    for i, pos in enumerate(range(0, len(bits), step)):
        chunk = bits[pos:pos + step]
        head = struct.pack("<HHBHHH", i, len(chunk) + 7, 0x01, width_bytes, pos // width_bytes, 0)
        out.append(packet(IMAGE_DATA, head + chunk, flags=0x10))
    out.append(packet(IMAGE_END))
    return b"".join(out)


def feed(mm=14):
    return packet(FEED, struct.pack("<BH", 1, mm))


# --- CUPS filter: PDF in, printer packets out. Standard library plus pdftoppm. ---

PRINT_WIDTH = 1600      # dots; checked on paper with testpage.py


def read_pbm(stream):
    """Yield (width, height, bits) for each page in a stream of binary PBM images."""
    while magic := stream.readline():
        if magic.strip() != b"P4":
            raise ValueError("unexpected output from pdftoppm")
        line = stream.readline()
        while line.startswith(b"#"):
            line = stream.readline()
        width, height = map(int, line.split())
        size = (width + 7) // 8 * height
        bits = stream.read(size)
        if len(bits) != size:
            raise ValueError("incomplete page from pdftoppm")
        yield width, height, bits


def centre(width, height, bits):
    """Crop or pad every row equally on both sides to PRINT_WIDTH dots."""
    stride = (width + 7) // 8
    spare = stride * 8 - width
    shift = (width - PRINT_WIDTH) // 2
    mask = (1 << PRINT_WIDTH) - 1
    rows = []
    for y in range(height):
        row = int.from_bytes(bits[y * stride:(y + 1) * stride], "big") >> spare
        row = row >> shift if shift >= 0 else row << -shift
        rows.append((row & mask).to_bytes(PRINT_WIDTH // 8, "big"))
    return rows


def main():
    import os
    import subprocess
    import sys

    if len(sys.argv) not in (6, 7):
        sys.exit("Usage: f82a job-id user title copies options [file]")
    options = {}
    try:
        with open(os.environ.get("PPD", ""), encoding="latin-1") as ppd:
            for line in ppd:
                for name in ("Darkness", "TrimBlank"):
                    if line.startswith(f"*Default{name}:"):
                        options[name] = line.split(":", 1)[1].strip()
    except OSError:
        pass
    for word in sys.argv[5].split():
        name, _, value = word.partition("=")
        options[name] = value
    darkness = options.get("Darkness", "8")
    darkness = min(15, max(1, int(darkness))) if darkness.isdigit() else 8
    trim = options.get("TrimBlank", "False").lower() == "true"

    source = open(sys.argv[6], "rb") if len(sys.argv) == 7 else sys.stdin.buffer
    render = subprocess.Popen(["pdftoppm", "-r", str(DPI), "-mono", "-"],
                              stdin=source, stdout=subprocess.PIPE)
    out = sys.stdout.buffer
    pages = 0
    for page in read_pbm(render.stdout):
        rows = centre(*page)
        if trim:
            while len(rows) > 1 and not any(rows[-1]):
                rows.pop()
        out.write(settings(darkness) + image(b"".join(rows), PRINT_WIDTH // 8) + feed())
        out.flush()
        pages += 1
        print(f"PAGE: {pages} 1", file=sys.stderr)
    if render.wait() or not pages:
        print("ERROR: could not render the document", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
