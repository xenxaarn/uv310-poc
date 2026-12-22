import os, time, termios, select, sys
d = sys.argv[1] if len(sys.argv) > 1 else "/dev/ttyUSB1"
fd = os.open(d, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
a = termios.tcgetattr(fd)
a[0] = 0; a[1] = 0; a[2] = termios.CS8 | termios.CREAD | termios.CLOCAL; a[3] = 0
a[4] = termios.B115200; a[5] = a[4]; a[6][termios.VMIN] = 0; a[6][termios.VTIME] = 0
termios.tcsetattr(fd, termios.TCSANOW, a); termios.tcflush(fd, termios.TCIOFLUSH)

def rd(sec):
    end = time.time() + sec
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

rd(0.3)
for cmd in ["AT+WL=wl ver", "AT+WL=wl isup", "AT+WL=wl version", "AT+WL=wl", "AT+WL=wl bss", "AT+WL=wl status", "AT^WIPLATFORM?", "AT^WIINFO"]:
    os.write(fd, (cmd + "\r").encode())
    out = rd(2.0)
    print("###", cmd, "len", len(out))
    print(repr(out))
    print(out.hex())
os.close(fd)
