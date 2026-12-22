#!/usr/bin/env python3
"""Probe every vendor interface for AT or DIAG responses over libusb."""
import struct, time, sys
import usb.core, usb.util

def crc(data):
    v = 0xffff
    for b in data:
        v ^= b
        for _ in range(8):
            v = (v >> 1) ^ 0x8408 if v & 1 else v >> 1
    return v ^ 0xffff

def encode(data):
    data += struct.pack("<H", crc(data))
    return data.replace(b"\x7d", b"\x7d\x5d").replace(b"\x7e", b"\x7d\x5e") + b"\x7e"

def decode(data):
    out = bytearray(); esc = False
    for b in data:
        if esc:
            out.append(b ^ 0x20); esc = False
        elif b == 0x7d:
            esc = True
        else:
            out.append(b)
    if esc or len(out) < 3 or crc(out[:-2]) != int.from_bytes(out[-2:], "little"):
        return None
    return bytes(out[:-2])

d = usb.core.find(idVendor=0x05c6, idProduct=0x6000)
if d is None:
    raise SystemExit("05c6:6000 not found")
cfg = d.get_active_configuration()
print("interfaces:", [i.bInterfaceNumber for i in cfg])

for intf in cfg:
    n = intf.bInterfaceNumber
    eps = list(intf)
    out_ep = next((e for e in eps if e.bEndpointAddress & 0x80 == 0), None)
    in_ep = next((e for e in eps if e.bEndpointAddress & 0x80), None)
    if not out_ep or not in_ep:
        continue
    detached = False
    try:
        if d.is_kernel_driver_active(n):
            d.detach_kernel_driver(n); detached = True
        usb.util.claim_interface(d, n)
        print("\n--- interface %d out=%02x in=%02x (detached=%s)" % (n, out_ep.bEndpointAddress, in_ep.bEndpointAddress, detached))
        tests = {
            "at": b"AT\r",
            "diag_v1": b"\x7e" + encode(b"\x4b\x0c" + b"\x00" * 12),
            "diag_v2": encode(b"\x4b\x0c" + b"\x00" * 12),
        }
        for name, payload in tests.items():
            try:
                d.write(out_ep.bEndpointAddress, payload, timeout=800)
            except Exception as e:
                print("  %-9s write err %s" % (name, e)); continue
            buf = b""; end = time.monotonic() + 1.2
            while time.monotonic() < end:
                try:
                    buf += bytes(d.read(in_ep.bEndpointAddress, 8192, timeout=200))
                except usb.core.USBTimeoutError:
                    continue
                except Exception as e:
                    print("  %-9s read err %s" % (name, e)); break
            print("  %-9s -> %s" % (name, buf[:160].hex() if buf else "<none>"))
            if buf:
                if name.startswith("diag"):
                    for x in buf.split(b"\x7e"):
                        if x:
                            r = decode(x)
                            if r: print("             decoded:", r.hex())
    except Exception as e:
        print("interface %d error: %s" % (n, e))
    finally:
        try: usb.util.release_interface(d, n)
        except Exception: pass
        if detached:
            try: d.attach_kernel_driver(n)
            except Exception: pass
usb.util.dispose_resources(d)
