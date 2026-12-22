#!/usr/bin/env python3
"""Try every plausible DIAG framing/line-state on interface 3 and report any reply."""
import struct, time, sys
import usb.core, usb.util

def crc(data):
    v = 0xffff
    for b in data:
        v ^= b
        for _ in range(8):
            v = (v >> 1) ^ 0x8408 if v & 1 else v >> 1
    return v ^ 0xffff

def esc(data):
    return data.replace(b"\x7d", b"\x7d\x5d").replace(b"\x7e", b"\x7d\x5e")

d = usb.core.find(idVendor=0x05c6, idProduct=0x6000)
if d is None:
    raise SystemExit("device missing")
cfg = d.get_active_configuration()
intf = cfg[(3, 0)]
out_ep = 0x04
in_ep = 0x85
detached = False
try:
    if d.is_kernel_driver_active(3):
        d.detach_kernel_driver(3); detached = True
    usb.util.claim_interface(d, 3)
    # line state + line coding
    for req, val, data in [
        (0x22, 0x0003, b""),                     # SET_CONTROL_LINE_STATE DTR|RTS
        (0x20, 0x0000, struct.pack("<IBBH", 115200, 0, 0, 8)),  # SET_LINE_CODING
    ]:
        try:
            d.ctrl_transfer(0x21, req, val, 3, data, timeout=1000)
            print("ctrl ok", hex(req))
        except Exception as e:
            print("ctrl fail", hex(req), e)
    for ep in (out_ep, in_ep):
        try:
            d.clear_halt(ep); print("clear_halt ok", hex(ep))
        except Exception as e:
            print("clear_halt fail", hex(ep), e)

    payload = b"\x4b\x0c" + b"\x00" * 12
    variants = {
        "hdlc_lead": b"\x7e" + esc(payload + struct.pack("<H", crc(payload))) + b"\x7e",
        "hdlc_nolead": esc(payload + struct.pack("<H", crc(payload))) + b"\x7e",
        "hdlc_leadsync": b"\x7e\x7e" + esc(payload + struct.pack("<H", crc(payload))) + b"\x7e",
        "raw": payload,
        "raw_cr": payload + b"\r",
    }
    for name, buf in variants.items():
        try:
            d.write(out_ep, buf, timeout=1200)
            print("write", name, "ok")
        except Exception as e:
            print("write", name, "fail", e); continue
        data = b""
        end = time.monotonic() + 1.5
        while time.monotonic() < end:
            try:
                data += bytes(d.read(in_ep, 8192, timeout=250))
            except usb.core.USBTimeoutError:
                continue
            except Exception as e:
                print("read", name, "fail", e); break
        print("read", name, "->", data.hex() if data else "<none>")
finally:
    try: usb.util.release_interface(d, 3)
    except Exception: pass
    if detached:
        try: d.attach_kernel_driver(3)
        except Exception: pass
    usb.util.dispose_resources(d)
