#!/usr/bin/env python3
"""Reset DMSS via IF3 0a and recover the stock 5-interface mode by ejecting the CD."""
import subprocess, sys, time
import usb.core, usb.util
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from efs_client import encode, decode

VID, PID = 0x05c6, 0x6000

def find4():
    d = usb.core.find(idVendor=VID, idProduct=PID)
    if d is None: return None
    try:
        cfg = d.get_active_configuration()
        if len(list(cfg)) != 4:
            usb.util.dispose_resources(d); return None
        return d
    except usb.core.USBError:
        try: usb.util.dispose_resources(d)
        except Exception: pass
        return None

def exchange(d, n, epout, epin, payload, timeout=2.0):
    det = False
    try:
        if d.is_kernel_driver_active(n):
            d.detach_kernel_driver(n); det = True
    except Exception: pass
    usb.util.claim_interface(d, n)
    try:
        d.write(epout, b"\x7e" + encode(payload), timeout=1500)
        buf = b""; end = time.monotonic() + timeout
        while time.monotonic() < end:
            try: buf += bytes(d.read(epin, 8192, timeout=200))
            except usb.core.USBTimeoutError: continue
            while b"\x7e" in buf:
                raw, buf = buf.split(b"\x7e", 1); r = decode(raw)
                if r: return r
        return None
    finally:
        try: usb.util.release_interface(d, n)
        except Exception: pass
        if det:
            try: d.attach_kernel_driver(n)
            except Exception: pass

d = find4()
if d:
    print("DMSS present; sending 0a")
    try:
        print("reset reply:", (lambda r: r.hex() if r else None)(exchange(d, 3, 0x04, 0x84, b"\x0a")))
    finally:
        usb.util.dispose_resources(d)
else:
    print("DMSS 4-interface not present")

print("waiting for 05c6:f000 or normal ...")
cd = False
end = time.monotonic() + 30
while time.monotonic() < end:
    x = usb.core.find(idVendor=VID, idProduct=0xf000)
    if x is not None:
        cd = True; usb.util.dispose_resources(x); break
    n = usb.core.find(idVendor=VID, idProduct=PID)
    if n is not None:
        try:
            if len(list(n.get_active_configuration())) == 5:
                print("already normal 5-interface"); usb.util.dispose_resources(n); sys.exit(0)
        except Exception: pass
        try: usb.util.dispose_resources(n)
        except Exception: pass
    time.sleep(1)
print("CD mode:", cd)
time.sleep(4)
disks = []
out = subprocess.check_output(["lsblk", "-b", "-P", "-o", "NAME,SIZE,TYPE,RO,MODEL"], text=True)
for line in out.splitlines():
    kv = dict(p.split("=", 1) for p in line.split() if "=" in p)
    if kv.get("SIZE") == "15052800" and kv.get("TYPE") in ("disk", "rom"):
        disks.append(kv.get("NAME"))
print("candidate CD:", disks)
for name in disks or ["sr0", "sr1"]:
    dev = "/dev/" + name
    r = subprocess.run(["eject", dev], capture_output=True, text=True)
    print("eject", dev, "rc", r.returncode, r.stdout.strip(), r.stderr.strip())
    if r.returncode == 0: break
print("waiting for normal 5-interface ...")
end = time.monotonic() + 45
while time.monotonic() < end:
    n = usb.core.find(idVendor=VID, idProduct=PID)
    if n is not None:
        try:
            if len(list(n.get_active_configuration())) == 5:
                print("normal restored"); usb.util.dispose_resources(n); sys.exit(0)
        except Exception: pass
        try: usb.util.dispose_resources(n)
        except Exception: pass
    time.sleep(1)
print("normal NOT restored")
sys.exit(1)
