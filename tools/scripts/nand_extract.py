#!/usr/bin/env python3
"""Parse a raw UV310 NAND dump (data+OOB, 2112 B/page) and extract partitions.

Usage:
  nand_extract.py <raw_dump> [outdir]

The raw dump is what `qrflash -b 0 -l 1024 -e -x -u i` produces: 1024 blocks of
64 pages, each page 2048 data + 64 OOB = 2112 bytes.

MIBIB table format (version 3):
  16-byte header: aa73ee55 dbbd5ee3 <version u32> <count u32>
  then 28-byte entries: name[16], start u32, size u32, attr u32
`start`/`size` are counts of 128 KiB blocks. A size of 0xffffffff means
"until end of die".
"""
import hashlib
import os
import struct
import sys

BLK = 135168          # 64 pages * 2112
PAGE = 2112
DATA = 2048
EBLK = 131072         # 128 KiB

def page_data(raw, blk, page):
    off = blk * BLK + page * PAGE
    return raw[off:off + DATA]

def read_partition(raw, start_blk, nblk):
    out = bytearray()
    for b in range(start_blk, start_blk + nblk):
        for p in range(64):
            chunk = page_data(raw, b, p)
            if len(chunk) < DATA:
                return bytes(out), False
            out += chunk
    return bytes(out), True

def find_table(raw):
    # table sits in the first MIBIB blocks; search for the magic and validate
    magic = bytes.fromhex("aa73ee55dbbd5ee3")
    pos = 0
    while True:
        idx = raw.find(magic, pos)
        if idx < 0:
            raise SystemExit("MIBIB magic not found")
        ver, count = struct.unpack_from("<II", raw, idx + 8)
        if ver in (2, 3) and 1 <= count <= 32:
            return idx
        pos = idx + 1

def parse_table(raw, idx):
    ver, count = struct.unpack_from("<II", raw, idx + 8)
    parts = []
    off = idx + 16
    for _ in range(count):
        name = raw[off:off + 16].split(b"\x00", 1)[0].decode(errors="replace")
        start, size, attr = struct.unpack_from("<III", raw, off + 16)
        # strip "0:" prefix if present
        clean = name[2:] if name.startswith("0:") else name
        parts.append((clean, start, size, attr))
        off += 28
    return ver, parts

def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    raw = open(sys.argv[1], "rb").read()
    outdir = sys.argv[2] if len(sys.argv) > 2 else "partitions"
    os.makedirs(outdir, exist_ok=True)

    total_blk = len(raw) // BLK
    idx = find_table(raw)
    ver, parts = parse_table(raw, idx)
    print(f"dump: {len(raw)} bytes = {total_blk} blocks")
    print(f"MIBIB magic @ {idx:#x}, table version {ver}, {len(parts)} partitions\n")
    print(f"{'name':<14}{'start':>8}{'size':>8}{'bytes':>12}  status")
    for name, start, size, attr in parts:
        nblk = (0x400 - start) if size == 0xffffffff else size
        data, complete = read_partition(raw, start, nblk)
        status = "ok" if complete else "INCOMPLETE (dump truncated)"
        if complete:
            path = os.path.join(outdir, f"{name}.bin")
            with open(path, "wb") as f:
                f.write(data)
            digest = hashlib.sha256(data).hexdigest()
            print(f"{name:<14}{start:#8x}{nblk:#8x}{len(data):>12}  {status}  {digest[:16]}")
        else:
            print(f"{name:<14}{start:#8x}{nblk:#8x}{len(data):>12}  {status}")

if __name__ == "__main__":
    main()
