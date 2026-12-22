#!/usr/bin/env python3
"""Probe one DMSS tty with 06/07. Usage: dmss_serial_one.py /dev/ttyUSB3"""
import os, select, sys, termios, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from efs_client import encode, decode

path = sys.argv[1]
fd = os.open(path, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
a = termios.tcgetattr(fd)
a[0] = 0; a[1] = 0
a[2] = termios.CS8 | termios.CREAD | termios.CLOCAL
a[3] = 0
a[4] = termios.B115200; a[5] = a[4]
a[6][termios.VMIN] = 0; a[6][termios.VTIME] = 20
termios.tcsetattr(fd, termios.TCSANOW, a)
termios.tcflush(fd, termios.TCIOFLUSH)

def read_for(seconds):
    out = b""; end = time.time() + seconds
    while time.time() < end:
        r, _, _ = select.select([fd], [], [], max(0, end - time.time()))
        if not r: break
        try: c = os.read(fd, 4096)
        except OSError: break
        if not c: break
        out += c
    return out

print("port", path)
for p in (b"\x06", b"\x07"):
    try:
        n = os.write(fd, b"\x7e" + encode(p))
        print("wrote", p.hex(), n, "bytes")
    except OSError as e:
        print("write", p.hex(), "error", e)
        continue
    raw = read_for(1.5)
    frames = []
    for piece in raw.split(b"\x7e"):
        r = decode(piece)
        if r: frames.append(r)
    print("  reply raw", raw.hex() if raw else "<none>", "frames", [f.hex() for f in frames])
os.close(fd)
