#!/usr/bin/env python3
"""Upload qtools NPRG9x00p.bin into the MDM9600 DMSS download channel and execute it."""
import hashlib, os, select, sys, termios, time
import usb.core, usb.util
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from efs_client import encode, decode

LDR = os.environ.get("UV310_LOADER", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "loaders", "NPRG9x00p.bin"))
PORT = "/dev/ttyUSB3"
LOAD_ADDR = 0x00100000
BLOCK = 1017

def open_tty(path):
    fd = os.open(path, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    a = termios.tcgetattr(fd)
    a[0] = 0; a[1] = 0
    a[2] = termios.CS8 | termios.CREAD | termios.CLOCAL
    a[3] = 0
    a[4] = termios.B115200; a[5] = a[4]
    a[6][termios.VMIN] = 0; a[6][termios.VTIME] = 10
    termios.tcsetattr(fd, termios.TCSANOW, a)
    termios.tcflush(fd, termios.TCIOFLUSH)
    return fd

def read_for(fd, seconds):
    out = b""; end = time.time() + seconds
    while time.time() < end:
        r, _, _ = select.select([fd], [], [], max(0, end - time.time()))
        if not r: break
        try: c = os.read(fd, 8192)
        except OSError: break
        if not c: break
        out += c
        # one complete HDLC frame is enough for an ack
        if out.count(b"\x7e") >= 2: break
    return out

def send(fd, payload, wait=0.6):
    os.write(fd, b"\x7e" + encode(payload))
    raw = read_for(fd, wait)
    frames = []
    for piece in raw.split(b"\x7e"):
        r = decode(piece)
        if r: frames.append(r)
    return raw, frames

def send_until_ack(fd, payload, wait=2.0, attempts=8, label=""):
    """First block after 0x07 can be slow; keep asking before declaring failure."""
    raw = b""
    for attempt in range(attempts):
        raw, frames = send(fd, payload, wait=wait)
        if frames:
            return raw, frames, attempt + 1
        if label:
            print(f"  no ack for {label}, attempt {attempt + 1}/{attempts}")
        time.sleep(0.2)
    return raw, [], attempts

raw = open(LDR, "rb").read()
print("loader bytes:", len(raw), "sha256:", hashlib.sha256(raw).hexdigest())
assert raw[-12:] == b"\xef\xbe\xad\xde" + (2).to_bytes(4, "little") + (LOAD_ADDR).to_bytes(4, "little"), "unexpected trailer"
body = raw[:-12]
print("payload bytes:", len(body), "load address:", hex(LOAD_ADDR), "blocks:", (len(body)+BLOCK-1)//BLOCK)

fd = open_tty(PORT)
try:
    raw_r, fr = send(fd, b"\x06")
    print("06:", raw_r.hex(), [f.hex() for f in fr])
    assert fr and fr[0] == b"\x02", "not in download mode"
    raw_r, fr = send(fd, b"\x07")
    print("07:", raw_r.hex(), [f.hex() for f in fr])
    time.sleep(0.5)

    t0 = time.time()
    retried = 0
    for off in range(0, len(body), BLOCK):
        data = body[off:off+BLOCK]
        addr = LOAD_ADDR + off
        cmd = bytes([0x0F]) + addr.to_bytes(4, "big") + len(data).to_bytes(2, "big") + data
        n = off // BLOCK + 1
        raw_r, fr, tries = send_until_ack(fd, cmd, wait=2.0, attempts=8, label=f"block {n}")
        retried += tries - 1
        if n <= 3 or n % 50 == 0 or n == (len(body)+BLOCK-1)//BLOCK:
            print(f"block {n}: addr={addr:#x} len={len(data)} reply={raw_r.hex() if raw_r else '<none>'} frames={[f.hex() for f in fr]} elapsed={time.time()-t0:.1f}s")
        if not fr:
            raise SystemExit(f"block {n} never acknowledged -- refusing to exec a corrupt loader")
    print("upload complete in %.1fs (%d retries)" % (time.time()-t0, retried))

    print("sending EXEC 05 ...")
    raw_r, fr = send(fd, bytes([0x05]) + LOAD_ADDR.to_bytes(4, "big"), wait=1.5)
    print("exec reply:", raw_r.hex() if raw_r else "<none>", [f.hex() for f in fr])
finally:
    try: os.close(fd)
    except Exception: pass

print("waiting for 1bbb:f000 RAM loader ...")
end = time.monotonic() + 30
while time.monotonic() < end:
    d = usb.core.find(idVendor=0x1bbb, idProduct=0xf000)
    if d is not None:
        cfg = d.get_active_configuration()
        topo = {i.bInterfaceNumber: sorted(e.bEndpointAddress for e in i) for i in cfg}
        print("FOUND 1bbb:f000 topology:", topo)
        usb.util.dispose_resources(d)
        sys.exit(0)
    time.sleep(1)
print("1bbb:f000 not observed")
# Try to leave DMSS cleanly if the control port still exists
if os.path.exists(PORT):
    try:
        fd = open_tty(PORT)
        raw_r, fr = send(fd, b"\x0a", wait=1.5)
        print("reset 0a:", raw_r.hex() if raw_r else "<none>", [f.hex() for f in fr])
        os.close(fd)
    except Exception as e:
        print("reset attempt failed:", e)
sys.exit(1)
