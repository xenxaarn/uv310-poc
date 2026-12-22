#!/usr/bin/env python3
# Minimal raw serial talker: at.py <dev> <baud> <cmd> [cmd...]
import os, sys, time, termios, select, binascii

def open_port(dev, baud=115200):
    fd = os.open(dev, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    attrs = termios.tcgetattr(fd)
    # iflag, oflag, cflag, lflag, ispeed, ospeed, cc
    attrs[0] = 0
    attrs[1] = 0
    attrs[2] = termios.CS8 | termios.CREAD | termios.CLOCAL
    attrs[3] = 0
    speed = getattr(termios, 'B%d' % baud)
    attrs[4] = speed
    attrs[5] = speed
    cc = attrs[6]
    cc[termios.VMIN] = 0
    cc[termios.VTIME] = 0
    termios.tcsetattr(fd, termios.TCSANOW, attrs)
    termios.tcflush(fd, termios.TCIOFLUSH)
    return fd

def drain(fd, ms):
    end = time.time() + ms/1000.0
    out = b''
    while time.time() < end:
        r,_,_ = select.select([fd], [], [], max(0, end-time.time()))
        if r:
            try:
                chunk = os.read(fd, 4096)
            except OSError:
                break
            if not chunk:
                break
            out += chunk
    return out

def show(b):
    if not b:
        print('  <no data>')
        return
    print('  ' + b.decode('latin-1').replace('\r','\\r').replace('\n','\\n'))

def main():
    dev = sys.argv[1]
    baud = int(sys.argv[2])
    cmds = sys.argv[3:]
    fd = open_port(dev, baud)
    drain(fd, 200)
    for c in cmds:
        payload = c.encode().decode('unicode_escape').encode('latin-1')
        print('>> %r' % payload)
        os.write(fd, payload)
        show(drain(fd, 700))
    os.close(fd)

main()
