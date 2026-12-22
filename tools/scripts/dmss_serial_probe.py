#!/usr/bin/env python3
"""Probe each DMSS tty with 06/07 HDLC commands and report responses."""
import os, select, sys, termios, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from efs_client import encode, decode

def open_tty(path):
    fd = os.open(path, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    a = termios.tcgetattr(fd)
    a[0] = 0; a[1] = 0
    a[2] = termios.CS8 | termios.CREAD | termios.CLOCAL
    a[3] = 0
    a[4] = termios.B115200; a[5] = a[4]
    a[6][termios.VMIN] = 0; a[6][termios.VTIME] = 30
    termios.tcsetattr(fd, termios.TCSANOW, a)
    termios.tcflush(fd, termios.TCIOFLUSH)
    return fd

def read_for(fd, seconds):
    out = b""; end = time.time() + seconds
    while time.time() < end:
        r, _, _ = select.select([fd], [], [], max(0, end - time.time()))
        if not r: break
        try: c = os.read(fd, 4096)
        except OSError: break
        if not c: break
        out += c
    return out

def cmd(fd, payload, wait=1.5):
    try:
        os.write(fd, b"\x7e" + encode(payload))
    except OSError as e:
        return b"WRITE_ERR:" + str(e).encode(), []
    raw = read_for(fd, wait)
    frames = [f for f in buf_decode(raw)]
    return raw, frames

def buf_decode(raw):
    for piece in raw.split(b"\x7e"):
        r = decode(piece)
        if r: yield r

for dev in ["/dev/ttyUSB0", "/dev/ttyUSB1", "/dev/ttyUSB2", "/dev/ttyUSB3"]:
    print(f"\n=== {dev} ===")
    try:
        fd = open_tty(dev)
    except Exception as e:
        print("open failed:", e); continue
    try:
        for p in (b"\x06", b"\x07"):
            raw, frames = cmd(fd, p)
            print(f"  {p.hex()} raw={raw.hex() if raw else '<none>'} frames={[f.hex() for f in frames]}")
    finally:
        os.close(fd)
