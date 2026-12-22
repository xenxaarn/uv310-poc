#!/usr/bin/env python3
# Probe Aleka/UV310 vendor AT command surface (from mislty docs) on a ttyUSB port.
import os, sys, time, termios, select, fcntl, struct

dev = sys.argv[1] if len(sys.argv) > 1 else "/dev/ttyUSB0"
baud = int(sys.argv[2]) if len(sys.argv) > 2 else 115200
cmds = [
 "AT", "ATE0", "ATI", "AT+CLAC", "AT^WIHELP", "AT^HELP", "AT+HELP", "AT$QCSYSMODE?",
 "AT^CONAME?", "AT^PROJECTNAME?", "AT^HWVER?", "AT^SWVER?", "AT^CIGOID?", "AT^UFIV?",
 "AT^APN?", "AT^HWCFG?", "AT^CARDLOCK?", "AT^CIGOM?", "AT^ALKM?",
 "AT+WIFI?", "AT^WIENABLE?", "AT^SSID?", "AT^WRSSID?", "AT^WFPWD?", "AT^WIMODE?",
 "AT^WIBAND?", "AT^WIFREQ?", "AT^WILIST?", "AT^WIWL?", "AT^WISTA?",
 "AT+NETMODE?", "AT+PHPREF?", "AT$QCPINSTAT?", "AT$QCPWRDN?", "AT$QCDMR?",
 "AT+CEMODE?", "AT+CEREG?", "AT+CGDCONT?", "AT+CGACT?", "AT+CGATT?", "AT+CSQ",
 "AT+COPS?", "AT+CREG?", "AT+CGREG?", "AT+CIMI", "AT+CPIN?", "AT+CFUN?",
 "AT+CMGF?", "AT+CSCS?", "AT+CNMI?", "AT+CGSN", "AT+GSN",
 "AT^DEBUG?", "AT^LOG?", "AT^SHELL?", "AT^CMD?", "AT^TEST?", "AT^DIAG?", "AT^ADB?",
 "AT^USB?", "AT^MODE?", "AT^BOOT?", "AT^REBOOT?", "AT^POWER?", "AT^MEM?", "AT^FS?",
]
fd = os.open(dev, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
a = termios.tcgetattr(fd)
a[0] = 0; a[1] = 0; a[2] = termios.CS8 | termios.CREAD | termios.CLOCAL; a[3] = 0
a[4] = getattr(termios, "B%d" % baud); a[5] = a[4]
a[6][termios.VMIN] = 0; a[6][termios.VTIME] = 0
termios.tcsetattr(fd, termios.TCSANOW, a)
try:
    fcntl.ioctl(fd, 0x5416, struct.pack("I", 0x002 | 0x004))
except OSError:
    pass
termios.tcflush(fd, termios.TCIOFLUSH)

def drain(ms):
    end = time.time() + ms / 1000.0
    out = b""
    while time.time() < end:
        r, _, _ = select.select([fd], [], [], max(0, end - time.time()))
        if r:
            try:
                c = os.read(fd, 4096)
            except OSError:
                break
            if not c:
                break
            out += c
    return out

drain(300)
for c in cmds:
    os.write(fd, c.encode() + b"\r")
    r = drain(400 if c in ("AT+CLAC", "AT^WIHELP") else 250)
    t = r.decode("latin-1").replace("\r", "").replace("\n", " | ").strip()
    print("%-26s -> %s" % (c, t if t else "<silent>"))
os.close(fd)
