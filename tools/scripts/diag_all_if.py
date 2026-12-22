#!/usr/bin/env python3
"""Probe DIAG/EFS2 opendir('/',) on every interface of 05c6:6000."""
import struct, sys, time
import usb.core, usb.util

def crc(data):
    v = 0xFFFF
    for b in data:
        v ^= b
        for _ in range(8):
            v = (v >> 1) ^ 0x8408 if v & 1 else v >> 1
    return v ^ 0xFFFF

def esc(data):
    return data.replace(b"\x7d", b"\x7d\x5d").replace(b"\x7e", b"\x7d\x5e")

def frame(payload):
    return b"\x7e" + esc(payload + struct.pack("<H", crc(payload))) + b"\x7e"

# EFS2 opendir "/" : 4b 13 cmd=11 00 path "/" NUL
payload = b"\x4b\x13" + struct.pack("<H", 11) + b"/\x00"
fr = frame(payload)
print("frame", fr.hex())

d = usb.core.find(idVendor=0x05c6, idProduct=0x6000)
if d is None:
    raise SystemExit("device missing")
cfg = d.get_active_configuration()
ifaces = {
    0: (0x01, 0x82, 0x81),
    1: (0x02, 0x83, None),
    2: (0x03, 0x84, None),
    3: (0x04, 0x85, None),
}
for num, (oep, iep, iep2) in ifaces.items():
    print(f"\n=== interface {num} OUT {oep:#x} IN {iep:#x} ===")
    detached = False
    try:
        if d.is_kernel_driver_active(num):
            d.detach_kernel_driver(num); detached = True
            print("detached kernel driver")
        usb.util.claim_interface(d, num)
    except Exception as e:
        print("claim/detach failed:", e)
        continue
    try:
        for ep in (oep, iep) + ((iep2,) if iep2 else ()):
            try:
                d.clear_halt(ep)
            except Exception:
                pass
        # try to set line state for serial-ish interfaces
        try:
            d.ctrl_transfer(0x21, 0x22, 0x0003, num, b"", timeout=500)
        except Exception:
            pass
        try:
            d.write(oep, fr, timeout=1500)
            print("write ok", len(fr))
        except Exception as e:
            print("write failed:", e)
            continue
        data = b""
        end = time.monotonic() + 2.0
        while time.monotonic() < end:
            try:
                chunk = bytes(d.read(iep, 4096, timeout=300))
            except usb.core.USBTimeoutError:
                continue
            except Exception as e:
                print("read failed:", e); break
            if chunk:
                data += chunk
                print("chunk", chunk.hex())
                if len(data) > 256: break
        print("total", len(data), data.hex() if data else "<none>")
        if data:
            print("ascii:", data.decode("latin-1", "replace"))
    finally:
        try: usb.util.release_interface(d, num)
        except Exception: pass
        if detached:
            try: d.attach_kernel_driver(num)
            except Exception: pass
usb.util.dispose_resources(d)
