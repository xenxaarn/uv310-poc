#!/usr/bin/env python3
"""Enter DMSS download mode via DIAG 0x3a and verify the 4-interface topology."""
import struct, sys, time
import usb.core, usb.util
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from efs_client import encode, decode

VID, PID = 0x05c6, 0x6000

def find(expected_ifaces):
    d = usb.core.find(idVendor=VID, idProduct=PID)
    if d is None:
        return None
    try:
        cfg = d.get_active_configuration()
        if len(list(cfg)) != expected_ifaces:
            usb.util.dispose_resources(d)
            return None
        topo = {i.bInterfaceNumber: sorted(e.bEndpointAddress for e in i) for i in cfg}
        return d, topo
    except usb.core.USBError:
        try: usb.util.dispose_resources(d)
        except Exception: pass
        return None

def exchange(d, ifnum, epout, epin, payload, timeout=2.0):
    det = False
    try:
        if d.is_kernel_driver_active(ifnum):
            d.detach_kernel_driver(ifnum); det = True
    except Exception:
        pass
    usb.util.claim_interface(d, ifnum)
    try:
        d.write(epout, b"\x7e" + encode(payload), timeout=1500)
        buf = b""; end = time.monotonic() + timeout
        while time.monotonic() < end:
            try: buf += bytes(d.read(epin, 4096, timeout=200))
            except usb.core.USBTimeoutError: continue
            while b"\x7e" in buf:
                raw, buf = buf.split(b"\x7e", 1)
                r = decode(raw)
                if r: return r
        return None
    finally:
        try: usb.util.release_interface(d, ifnum)
        except Exception: pass
        if det:
            try: d.attach_kernel_driver(ifnum)
            except Exception: pass

d, topo = find(5)
if d is None:
    raise SystemExit("normal 5-interface 05c6:6000 not found")
print("normal topology:", topo)
try:
    r = exchange(d, 3, 0x04, 0x85, b"\x3a")
    print("0x3a reply:", r.hex() if r else "<none>")
finally:
    usb.util.dispose_resources(d)
print("waiting for 4-interface DMSS ...")
end = time.monotonic() + 30
while time.monotonic() < end:
    got = find(4)
    if got:
        d, topo = got
        print("DMSS topology:", topo)
        print("device:", d.idVendor, d.idProduct, "bcdDevice", hex(d.bcdDevice))
        usb.util.dispose_resources(d)
        raise SystemExit(0)
    time.sleep(1)
print("DMSS topology not observed")
raise SystemExit(1)
