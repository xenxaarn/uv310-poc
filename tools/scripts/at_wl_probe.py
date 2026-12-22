#!/usr/bin/env python3
import os, sys, time, termios, select
dev = sys.argv[1] if len(sys.argv) > 1 else "/dev/ttyUSB1"
baud = int(sys.argv[2]) if len(sys.argv) > 2 else 115200
cmds = [
 "AT^WIPLATFORM?", "AT^WIINFO?", "AT^WIPARANGE?", "AT^WIDATARATE?", "AT^WIPOW?",
 "AT^WITX?", "AT^WIRX?", "AT^WIRPCKG?", "AT^WITHREAD?", "AT^WIAP?", "AT^WIAPAUTH?",
 "AT^WIWEP?", "AT^FWAVE?", "AT^TSELRF?", "AT^WL?", "AT^WLC?",
 "AT+WL=wl ver", "AT+WL=wl isup", "AT+WL=wl memuse", "AT+WL=wl msglevel",
 "AT+WL=wl phytype", "AT+WL=wl band", "AT+WL=wl chanspec", "AT+WL=wl status",
 "AT+WL=wl bss", "AT+WL=wl country", "AT+WL=wl scan",
]
fd = os.open(dev, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
a = termios.tcgetattr(fd)
a[0] = 0; a[1] = 0; a[2] = termios.CS8 | termios.CREAD | termios.CLOCAL; a[3] = 0
a[4] = getattr(termios, "B%d" % baud); a[5] = a[4]
a[6][termios.VMIN] = 0; a[6][termios.VTIME] = 0
termios.tcsetattr(fd, termios.TCSANOW, a)
termios.tcflush(fd, termios.TCIOFLUSH)

def drain(ms):
    end = time.time() + ms / 1000.0
    out = b""
    while time.time() < end:
        r, _, _ = select.select([fd], [], [], max(0, end - time.time()))
        if r:
            try:
                c = os.read(fd, 8192)
            except OSError:
                break
            if not c:
                break
            out += c
    return out

drain(300)
for c in cmds:
    os.write(fd, c.encode() + b"\r")
    t = drain(500).decode("latin-1").replace("\r", "").replace("\n", " | ").strip()
    print("%-28s -> %s" % (c, t if t else "<silent>"))
os.close(fd)
