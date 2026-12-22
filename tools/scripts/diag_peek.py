#!/usr/bin/env python3
"""Probe DIAG PEEKB memory reads on the UV310."""
import struct, sys, time
import usb.core, usb.util
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from efs_client import crc, encode, decode

d = usb.core.find(idVendor=0x05c6, idProduct=0x6000)
if d is None: raise SystemExit("device missing")
det = False
if d.is_kernel_driver_active(3):
    d.detach_kernel_driver(3); det = True
usb.util.claim_interface(d, 3)
buf = b""

def send(pkt, timeout=2.5):
    global buf
    d.write(0x04, encode(pkt), timeout=1500)
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        try: buf += bytes(d.read(0x85, 8192, timeout=200))
        except usb.core.USBTimeoutError: continue
        while b"\x7e" in buf:
            raw, buf = buf.split(b"\x7e", 1)
            r = decode(raw)
            if r: return r
    return None

addrs = [0x00000000, 0x00010000, 0x08000000, 0x08010000, 0x10000000,
         0x20000000, 0x30000000, 0x40000000, 0x80000000, 0x88000000,
         0x90000000, 0xa0000000, 0xc0000000, 0xc1000000, 0xffff0000]
try:
    for a in addrs:
        pkt = bytes([2]) + struct.pack("<IH", a, 16)
        r = send(pkt)
        if r is None:
            print(f"{a:#010x} -> <no reply>")
        elif r[0] == 2 and len(r) >= 22:
            addr, n = struct.unpack("<IH", r[1:7])
            print(f"{a:#010x} -> OK addr={addr:#010x} n={n} data={r[7:7+n].hex()}")
        else:
            print(f"{a:#010x} -> opcode={r[0]:#x} {r.hex()}")
finally:
    usb.util.release_interface(d, 3)
    if det:
        try: d.attach_kernel_driver(3)
        except Exception: pass
    usb.util.dispose_resources(d)
