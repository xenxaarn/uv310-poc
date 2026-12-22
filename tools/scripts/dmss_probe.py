#!/usr/bin/env python3
"""Probe DMSS IF0 for QDLOAD streaming, optionally execute the 68-byte applet,
then recover the device through the documented RESET + CD-eject chain."""
import os, struct, subprocess, sys, time
import usb.core, usb.util
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from efs_client import encode, decode

VID, PID = 0x05c6, 0x6000
APPLET = os.environ.get("UV310_APPLET", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "applets", "hello-ram.bin"))

def find4():
    d = usb.core.find(idVendor=VID, idProduct=PID)
    if d is None: return None
    try:
        cfg = d.get_active_configuration()
        if len(list(cfg)) != 4:
            usb.util.dispose_resources(d); return None
        topo = {i.bInterfaceNumber: sorted(e.bEndpointAddress for e in i) for i in cfg}
        return d, topo
    except usb.core.USBError:
        try: usb.util.dispose_resources(d)
        except Exception: pass
        return None

def claim(d, n):
    det = False
    try:
        if d.is_kernel_driver_active(n):
            d.detach_kernel_driver(n); det = True
    except Exception:
        pass
    usb.util.claim_interface(d, n)
    return det

def unclaim(d, n, det):
    try: usb.util.release_interface(d, n)
    except Exception: pass
    if det:
        try: d.attach_kernel_driver(n)
        except Exception: pass

def exchange(d, n, epout, epin, payload, framed=True, timeout=2.0):
    det = claim(d, n)
    try:
        wire = (b"\x7e" + encode(payload)) if framed else payload
        d.write(epout, wire, timeout=1500)
        buf = b""; end = time.monotonic() + timeout
        while time.monotonic() < end:
            try: buf += bytes(d.read(epin, 8192, timeout=200))
            except usb.core.USBTimeoutError: continue
        return buf
    finally:
        unclaim(d, n, det)

def frames(buf):
    out = []
    for raw in buf.split(b"\x7e"):
        r = decode(raw)
        if r: out.append(r)
    return out

def recover():
    print("waiting for 05c6:f000 CD ...")
    end = time.monotonic() + 30
    seen_cd = False
    while time.monotonic() < end:
        d = usb.core.find(idVendor=VID, idProduct=0xf000)
        if d is not None:
            seen_cd = True
            usb.util.dispose_resources(d)
            break
        time.sleep(1)
    print("CD mode observed:", seen_cd)
    time.sleep(4)
    # find the 15,052,800-byte read-only USB disk
    disks = []
    try:
        out = subprocess.check_output(["lsblk", "-b", "-P", "-o", "NAME,SIZE,TYPE,RO,MODEL"], text=True)
        for line in out.splitlines():
            kv = dict(p.split("=", 1) for p in line.split() if "=" in p)
            if kv.get("SIZE") == "15052800" and kv.get("TYPE") in ("disk", "rom"):
                disks.append(kv.get("NAME"))
    except Exception as e:
        print("lsblk failed:", e)
    print("candidate CD disks:", disks)
    for name in disks or ["sr0"]:
        dev = "/dev/" + name
        print("eject", dev)
        r = subprocess.run(["eject", dev], capture_output=True, text=True)
        print("eject rc", r.returncode, r.stdout.strip(), r.stderr.strip())
        if r.returncode == 0:
            break
    print("waiting for normal 5-interface ...")
    end = time.monotonic() + 40
    while time.monotonic() < end:
        d = usb.core.find(idVendor=VID, idProduct=PID)
        if d is not None:
            try:
                cfg = d.get_active_configuration()
                if len(list(cfg)) == 5:
                    print("normal topology restored")
                    usb.util.dispose_resources(d)
                    return True
            except usb.core.USBError:
                pass
            try: usb.util.dispose_resources(d)
            except Exception: pass
        time.sleep(1)
    print("normal topology NOT restored")
    return False

def main():
    got = find4()
    if not got:
        print("DMSS 4-interface device not present"); return 1
    d, topo = got
    print("DMSS topology:", topo)
    try:
        # Verify IF3 control channel
        buf = exchange(d, 3, 0x04, 0x84, b"\x06")
        print("IF3 06 raw:", buf.hex(), "frames:", [f.hex() for f in frames(buf)])
        buf = exchange(d, 3, 0x04, 0x84, b"\x07")
        print("IF3 07 raw:", buf.hex(), "frames:", [f.hex() for f in frames(buf)])

        code = open(APPLET, "rb").read()
        hello = b"\x01QCOM fast download protocol host\x03### "

        print("IF0 raw hello ...")
        buf = exchange(d, 0, 0x01, 0x81, hello, framed=False, timeout=2.5)
        print("  raw:", buf.hex() if buf else "<none>")
        framed_hello = False
        if b"QCOM" in buf:
            print("  -> raw QDLOAD response")
        else:
            print("IF0 framed hello ...")
            buf = exchange(d, 0, 0x01, 0x81, hello, framed=True, timeout=2.5)
            print("  framed:", buf.hex() if buf else "<none>",
                  "frames:", [f.hex() for f in frames(buf)])
            framed_hello = b"QCOM" in buf

        if b"QCOM" in buf or framed_hello:
            print("QDLOAD handshake detected; sending 68-byte applet ...")
            if framed_hello:
                buf = exchange(d, 0, 0x01, 0x81, b"\x11\x00" + code, framed=True, timeout=4.0)
                print("EXEC framed raw:", buf.hex() if buf else "<none>")
                print("EXEC framed frames:", [f.hex() for f in frames(buf)])
            else:
                buf = exchange(d, 0, 0x01, 0x81, b"\x11\x00" + code, framed=False, timeout=4.0)
                print("EXEC raw:", buf.hex() if buf else "<none>")
        else:
            print("No QDLOAD handshake on IF0")

        # Reset back to stock through IF3
        print("sending IF3 RESET 0a ...")
        buf = exchange(d, 3, 0x04, 0x84, b"\x0a", timeout=2.0)
        print("reset raw:", buf.hex() if buf else "<none>", "frames:", [f.hex() for f in frames(buf)])
    finally:
        try: usb.util.dispose_resources(d)
        except Exception: pass

    ok = recover()
    return 0 if ok else 2

if __name__ == "__main__":
    sys.exit(main())
