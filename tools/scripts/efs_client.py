#!/usr/bin/env python3
"""Small read-only EFS2 client for the UV310 DIAG endpoint (interface 3)."""
import argparse, os, struct, sys, time
import usb.core, usb.util

SUBSYS = 19

def crc(data):
    v = 0xFFFF
    for b in data:
        v ^= b
        for _ in range(8):
            v = (v >> 1) ^ 0x8408 if v & 1 else v >> 1
    return v ^ 0xFFFF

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

class EFS:
    def __init__(self):
        self.d = usb.core.find(idVendor=0x05c6, idProduct=0x6000)
        if self.d is None:
            raise SystemExit("device 05c6:6000 not found")
        self.detached = False
        try:
            if self.d.is_kernel_driver_active(3):
                self.d.detach_kernel_driver(3); self.detached = True
        except Exception:
            pass
        usb.util.claim_interface(self.d, 3)
        self.buf = b""
    def request(self, cmd, body=b"", timeout=4.0):
        packet = bytes([0x4B, SUBSYS]) + struct.pack("<H", cmd) + body
        self.d.write(0x04, encode(packet), timeout=1500)
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                self.buf += bytes(self.d.read(0x85, 8192, timeout=200))
            except usb.core.USBTimeoutError:
                continue
            while b"\x7e" in self.buf:
                raw, self.buf = self.buf.split(b"\x7e", 1)
                reply = decode(raw)
                if reply and reply[:4] == packet[:4]:
                    return reply
        raise TimeoutError(f"no reply to cmd {cmd}")
    def close(self):
        try: usb.util.release_interface(self.d, 3)
        except Exception: pass
        if self.detached:
            try: self.d.attach_kernel_driver(3)
            except Exception: pass
        usb.util.dispose_resources(self.d)

    def opendir(self, path):
        r = self.request(11, path.encode() + b"\0")
        if len(r) < 12: raise ValueError("short opendir reply")
        fd, err = struct.unpack("<Ii", r[4:12])
        if err: raise OSError(err, os.strerror(err) if err < 100 else "efs", path)
        return fd
    def readdir(self, fd):
        seq = 1
        while True:
            r = self.request(12, struct.pack("<II", fd, seq))
            if len(r) < 40: raise ValueError("short readdir reply")
            gotfd, gotseq, err, kind, mode, size, at, mt, ct = struct.unpack("<I8i", r[4:40])
            if err == 0 and not r[40:].split(b"\0")[0]:
                return
            if err:
                if err == 5: return  # end of dir
                raise OSError(err, "readdir")
            name = r[40:].split(b"\0")[0].decode("utf-8", "replace")
            yield name, kind, mode, size
            seq += 1
    def closedir(self, fd):
        try: self.request(13, struct.pack("<I", fd))
        except Exception: pass

    def open(self, path, flags=0):
        r = self.request(2, struct.pack("<II", flags, 0) + path.encode() + b"\0")
        if len(r) < 12: raise ValueError("short open reply")
        fd, err = struct.unpack("<Ii", r[4:12])
        if err: raise OSError(err, os.strerror(err) if err < 100 else "efs", path)
        return fd
    def read(self, fd, offset, count):
        r = self.request(4, struct.pack("<iII", fd, count, offset))
        if len(r) < 20: raise ValueError("short read reply")
        gotfd, gotoff, actual, err = struct.unpack("<iIii", r[4:20])
        if err: raise OSError(err, "read")
        return r[20:20+actual]
    def close_file(self, fd):
        try: self.request(3, struct.pack("<i", fd))
        except Exception: pass

def fmt_mode(mode, kind):
    if kind == 1: return "d"
    return "-"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["ls", "cat", "stat"])
    ap.add_argument("path")
    ap.add_argument("--out")
    ap.add_argument("--max", type=int, default=4*1024*1024)
    a = ap.parse_args()
    e = EFS()
    try:
        if a.cmd == "ls":
            fd = e.opendir(a.path)
            try:
                rows = list(e.readdir(fd))
            finally:
                e.closedir(fd)
            for name, kind, mode, size in sorted(rows):
                print(f"{fmt_mode(mode,kind)} {oct(mode)} {size:10d}  {name}")
            print(f"-- {len(rows)} entries")
        elif a.cmd == "cat":
            fd = e.open(a.path)
            try:
                out = b""
                off = 0
                while len(out) < a.max:
                    chunk = e.read(fd, off, min(1024, a.max - len(out)))
                    if not chunk: break
                    out += chunk; off += len(chunk)
            finally:
                e.close_file(fd)
            if a.out:
                open(a.out, "wb").write(out); print(f"wrote {len(out)} bytes to {a.out}")
            else:
                sys.stdout.buffer.write(out)
        elif a.cmd == "stat":
            fd = e.open(a.path)
            e.close_file(fd)
            print("open ok", fd)
    finally:
        e.close()

if __name__ == "__main__":
    main()
