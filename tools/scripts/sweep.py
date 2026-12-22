#!/usr/bin/env python3
import os, sys, time, termios, select, fcntl, struct

dev = sys.argv[1]
baud = int(sys.argv[2])

CMDS = [
 # standard / sanity
 "AT", "ATE0", "ATI", "AT+CGMI", "AT+CGMM", "AT+CGMR", "AT+GCAP",
 "AT+CGSN", "AT+GSN", "AT+CIMI", "AT+CPIN?", "AT+CFUN?", "AT+CPAS",
 "AT+CREG?", "AT+CGREG?", "AT+CSQ", "AT+COPS?", "AT+CGATT?",
 "AT+CGDCONT?", "AT+CGACT?", "AT+CGPADDR", "AT+CNUM", "AT+CMGF?",
 # vendor / qualcomm
 "AT$QCPWRDN", "AT$QCPWRDN=?", "AT$QCDMG", "AT$QCDMG=?",
 "AT$QCSYSMODE?", "AT$QCVERSION?", "AT$QCTER", "AT$QCPDPP=?",
 "AT$QCRMCALL=?", "AT$QCMIP?", "AT$QCMIPGETP", "AT$QCSIMSTAT?",
 "AT$QCDBG?", "AT$QCDBG=1", "AT+QCDBG=1", "AT$QCQMI?",
 # shell / exec candidates
 "AT+SYSCMD=?", "AT$SYSCMD=?", "AT+SHELL=?", "AT+ENGSHELL?",
 "AT+QCSHELL=?", "AT$QCSHELL=?", "AT+CMD=?",
 # usb composition / adb candidates
 "AT+ADB?", "AT+ADB=?", "AT+USBDEBUG?", "AT+USBDEBUG=?",
 "AT+USBMODE?", "AT+USBMODE=?", "AT+USBCFG?", "AT+USBCFG=?",
 "AT+SETUSB=?", "AT+USBCOMP=?", "AT+SETCOMP=?",
 "AT+QCFG=?", "AT+QCFG=\"usbcfg\"", "AT+QCFG=\"usbnet\"",
 # android-ish
 "AT+SWITCH=?", "AT+REBOOT=?", "AT+RESET=?",
]

fd = os.open(dev, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
a = termios.tcgetattr(fd)
a[0]=0; a[1]=0; a[2]=termios.CS8|termios.CREAD|termios.CLOCAL; a[3]=0
a[4]=getattr(termios,'B%d'%baud); a[5]=a[4]
a[6][termios.VMIN]=0; a[6][termios.VTIME]=0
termios.tcsetattr(fd, termios.TCSANOW, a)
# raise DTR + RTS
TIOCMBIS=0x5416; TIOCM_DTR=0x002; TIOCM_RTS=0x004
try:
    fcntl.ioctl(fd, TIOCMBIS, struct.pack('I', TIOCM_DTR|TIOCM_RTS))
    print("# DTR+RTS asserted")
except OSError as e:
    print("# ioctl failed:", e)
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

drain(300)
for c in CMDS:
    os.write(fd, c.encode()+b'\r')
    r = drain(450)
    txt = r.decode('latin-1').replace('\r','').replace('\n',' | ').strip()
    print('%-28s -> %s' % (c, txt if txt else '<silent>'))
os.close(fd)
