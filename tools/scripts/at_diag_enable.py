import os, time, termios, select, sys
dev = sys.argv[1] if len(sys.argv) > 1 else "/dev/ttyUSB1"
fd = os.open(dev, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
a = termios.tcgetattr(fd)
a[0] = 0; a[1] = 0; a[2] = termios.CS8 | termios.CREAD | termios.CLOCAL; a[3] = 0
a[4] = termios.B115200; a[5] = a[4]; a[6][termios.VMIN] = 0; a[6][termios.VTIME] = 0
termios.tcsetattr(fd, termios.TCSANOW, a); termios.tcflush(fd, termios.TCIOFLUSH)

def rd(sec):
    end = time.time() + sec; out = b""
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

def cmd(c, wait=0.45):
    os.write(fd, (c + "\r").encode())
    return rd(wait).decode("latin-1", "replace").replace("\r", "").replace("\n", " | ").strip()

rd(0.3)
tests = []
for v in ["0", "1", "2", "3", "1,1", "1,0", "0,1", "0,0", "2,1", "2,0"]:
    tests.append("AT$QCDMR=" + v)
for c in ["AT$QCDGEN?", "AT$QCDGEN=1", "AT$QCDGEN=0", "AT$QCTER?", "AT$QCTER=1", "AT$QCTER=0",
          "AT$QCDBG?", "AT$QCDBG=1", "AT$QCDBG=0",
          "AT^DDSETEX?", "AT^DDSETEX=1", "AT^DDSETEX=2", "AT^DDSETEX=0",
          "AT^DSDORMANT?", "AT^DSDORMANT=1", "AT^DSDORMANT=0",
          "AT+WIFI?", "AT+CFUN?"]:
    tests.append(c)
for c in tests:
    r = cmd(c, 0.7 if "DDSETEX=2" in c else 0.45)
    print("%-22s -> %s" % (c, r if r else "<silent>"))
    # health check
    h = cmd("AT", 0.3)
    if h != "| OK |" and "OK" not in h:
        print("  !! AT health after command:", h)
        break
os.close(fd)
