#!/usr/bin/env python3
# Minimal Qualcomm DIAG client: HDLC framing + CRC-16/X25, version + EFS readdir.
import os, sys, time, termios, select, struct

DEV = sys.argv[1] if len(sys.argv) > 1 else "/dev/ttyUSB3"
BAUD = int(sys.argv[2]) if len(sys.argv) > 2 else 115200

def crc16(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            if crc & 1:
                crc = (crc >> 1) ^ 0x8408
            else:
                crc >>= 1
    return crc ^ 0xFFFF

def escape(data: bytes) -> bytes:
    out = bytearray()
    for b in data:
        if b == 0x7D:
            out += b"\x7d\x5d"
        elif b == 0x7E:
            out += b"\x7d\x5e"
        else:
            out.append(b)
    return bytes(out)

def unescape(data: bytes) -> bytes:
    out = bytearray(); i = 0
    while i < len(data):
        if data[i] == 0x7D and i + 1 < len(data):
            out.append(data[i + 1] ^ 0x20); i += 2
        else:
            out.append(data[i]); i += 1
    return bytes(out)

def frame(payload: bytes) -> bytes:
    body = payload + struct.pack("<H", crc16(payload))
    return b"\x7e" + escape(body) + b"\x7e"

fd = os.open(DEV, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
a = termios.tcgetattr(fd)
a[0] = 0; a[1] = 0; a[2] = termios.CS8 | termios.CREAD | termios.CLOCAL; a[3] = 0
a[4] = getattr(termios, "B%d" % BAUD); a[5] = a[4]
a[6][termios.VMIN] = 0; a[6][termios.VTIME] = 0
termios.tcsetattr(fd, termios.TCSANOW, a)
termios.tcflush(fd, termios.TCIOFLUSH)

def read_frames(seconds=2.0):
    end = time.time() + seconds
    buf = b""
    frames = []
    while time.time() < end:
        r, _, _ = select.select([fd], [], [], max(0, end - time.time()))
        if not r:
            continue
        try:
            chunk = os.read(fd, 8192)
        except OSError:
            break
        buf += chunk
        while b"\x7e" in buf:
            pre, _, buf = buf.partition(b"\x7e")
            if not pre:
                continue
            raw = unescape(pre)
            if len(raw) < 3:
                continue
            body, got = raw[:-2], struct.unpack("<H", raw[-2:])[0]
            if crc16(body) != got:
                continue
            frames.append(body)
    return frames

def xfer(payload, wait=2.0):
    os.write(fd, frame(payload))
    return read_frames(wait)

print("VERSION:")
for f in xfer(b"\x4b\x0c" + b"\x00" * 12, 2.5):
    print("  ", f.hex(), "|", f.decode("latin-1", "replace"))

def efs(cmd, body=b"", wait=2.0):
    return xfer(b"\x4b\x13" + struct.pack("<H", cmd) + body, wait)

print("EFS opendir /:")
for f in efs(11, b"/\x00", 2.5):
    print("  ", f.hex())

# Try to parse opendir handle from first response
print("done")
os.close(fd)
