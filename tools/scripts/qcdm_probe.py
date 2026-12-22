#!/usr/bin/env python3
# Probe a port with QCDM version request and QMI sync, plus hexdump.
import os, sys, time, termios, select

dev = sys.argv[1]; baud = int(sys.argv[2])

fd = os.open(dev, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
a = termios.tcgetattr(fd)
a[0]=0; a[1]=0; a[2]=termios.CS8|termios.CREAD|termios.CLOCAL; a[3]=0
a[4]=getattr(termios,'B%d'%baud); a[5]=a[4]
a[6][termios.VMIN]=0; a[6][termios.VTIME]=0
termios.tcsetattr(fd, termios.TCSANOW, a)
termios.tcflush(fd, termios.TCIOFLUSH)

def drain(ms):
    end=time.time()+ms/1000.0; out=b''
    while time.time()<end:
        r,_,_=select.select([fd],[],[],max(0,end-time.time()))
        if r:
            try: c=os.read(fd,4096)
            except OSError: break
            if not c: break
            out+=c
    return out

def hx(b):
    print('  ', b.hex(' ') if b else '<no data>')

# QCDM version request: 0x4b len_lo len_hi cmd
# Standard: 4b 0c 00 00 00 00 00 00 00 00 00 00 00 00 (cmd 0x00 = version?)
qcdm_ver = bytes([0x4b,0x0c,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00])
# QCDM status request cmd 0x0c? try a few
qcdm_status = bytes([0x4b,0x04,0x00,0x0c])
# QMI sync request
qmi_sync = bytes([0x01,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00])
# DM "version" alternate
tests = [('QCDM_VERSION', qcdm_ver), ('QCDM_STATUS', qcdm_status), ('QMI_SYNC', qmi_sync)]
for name, p in tests:
    print('>>', name, p.hex(' '))
    os.write(fd, p)
    hx(drain(900))
os.close(fd)
