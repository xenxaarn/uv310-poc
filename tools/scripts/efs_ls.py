#!/usr/bin/env python3
"""EFS2 directory lister over libusb, with kernel-driver detach/rebind for interface 3."""
import struct, time, sys, json
import usb.core, usb.util

PATH = sys.argv[1] if len(sys.argv) > 1 else "/"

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
print("interfaces:", [i.bInterfaceNumber for i in cfg], "endpoints:",
      {i.bInterfaceNumber: [hex(e.bEndpointAddress) for e in i] for i in cfg})

IF = 3
detached = False
try:
    if d.is_kernel_driver_active(IF):
        d.detach_kernel_driver(IF)
        detached = True
        print("detached kernel driver from interface", IF)
except Exception as e:
    print("kernel driver check:", e)

usb.util.claim_interface(d, IF)
print("claimed interface", IF)

def request(cmd, body=b"", timeout=3.0):
    packet = bytes([75, 19]) + struct.pack("<H", cmd) + body
    d.write(0x04, encode(packet), timeout=1000)
    buf = b""
    end = time.monotonic() + timeout
    while time.monotonic() < end and len(buf) < 65536:
        try:
            buf += bytes(d.read(0x85, 8192, timeout=200))
        except usb.core.USBTimeoutError:
            continue
        while b"\x7e" in buf:
            raw, buf = buf.split(b"\x7e", 1)
            r = decode(raw)
            if r and (r[:4] == packet[:4] or r[0] in (19, 20, 21, 24, 71)):
                print("reply:", r[:16].hex())
                return r
    raise TimeoutError("no matching reply for cmd %d" % cmd)

try:
    r = request(11, PATH.encode() + b"\0")
    print("opendir raw:", r.hex())
    if r[:4] != bytes([75, 19, 11, 0]) or len(r) < 12:
        raise SystemExit("unexpected opendir reply")
    handle, errno = struct.unpack("<Ii", r[4:12])
    print("handle", handle, "errno", errno)
    if errno == 0:
        for seq in range(1, 200):
            r = request(12, struct.pack("<II", handle, seq))
            if len(r) < 40 or r[:4] != bytes([75, 19, 12, 0]):
                print("readdir stop:", r.hex())
                break
            gotfd, gotseq, err, kind, mode, size, at, mt, ct = struct.unpack("<I8i", r[4:40])
            if err:
                print("readdir errno", err, "seq", seq)
                break
            name = r[40:].split(b"\0")[0].decode("utf-8", "replace")
            if not name:
                print("(end)")
                break
            print("%-40s kind=%-3d mode=%s size=%d" % (name, kind, oct(mode), size))
        try:
            r = request(13, struct.pack("<I", handle))
            print("closedir errno:", int.from_bytes(r[4:8], "little") if len(r) >= 8 else "?")
        except Exception as e:
            print("closedir:", e)
except Exception as e:
    print("ERROR:", type(e).__name__, e)
finally:
    usb.util.release_interface(d, IF)
    if detached:
        try:
            d.attach_kernel_driver(IF)
            print("reattached kernel driver to interface", IF)
        except Exception as e:
            print("reattach failed:", e)
    usb.util.dispose_resources(d)
