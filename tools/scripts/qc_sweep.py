#!/usr/bin/env python3
# Sweep Qualcomm $QC vendor query commands; unknown commands are harmless ERRORs.
import os, sys, time, termios, select, fcntl, struct

dev = sys.argv[1]; baud = int(sys.argv[2])
base = ["QCPWRDN","QCDMG","QCSYSMODE","QCVERSION","QCTER","QCPDPP","QCRMCALL",
 "QCMIP","QCMIPP","QCSIMSTAT","QCDBG","QCQMI","QCNET","QCRMEV","QCOTA","QCSMS",
 "QCCNMI","QCPIN","QCSIM","QCSPN","QCBAND","QCPRD","QCACL","QCPDPCFG","QCEFS",
 "QCDLOAD","QCDMODE","QCUSB","QCUSBCFG","QCCOMP","QCMODE","QCBOOT","QCFS","QCDIR",
 "QCSHELL","QCSH","QCFTM","QCIMEI","QCMDN","QCRUIM","QCUIM","QCAPN","QCCOPS",
 "QCNETMODE","QCPLMN","QCBANDCFG","QCLOCK","QCPOWER","QCTEMP","QCVER","QCHW",
 "QCSW","QCSN","QCMB","QCSMSMODE","QCSMSI","QCMMS","QCBC","QCCB","QCCBM",
 "QCCWA","QCCFUN","QCWIR","QCWCDMA","QCHDR","QCLTE","QCGSM","QCUMTS","QCEVDO",
 "QCC2K","QC1X","QCHYBRID","QCSYS","QCSYSINFO","QCINFO","QCDEVINFO","QCPRODUCT",
 "QCMODEL","QCBUILD","QCDATE","QCTIME","QCUPTIME","QCMEM","QCFLASH","QCNAND",
 "QCEMMC","QCSD","QCFSVER","QCFSTYPE","QCMOUNT","QCPART","QCPARTITION","QCBLOCK",
 "QCRAW","QCDUMP","QCTRACE","QCLOG","QCDEBUG","QCENG","QCTEST","QCFACTORY",
 "QCUNLOCK","QCSIMLOCK","QCNETLOCK","QCSPLOCK","QCPINLOCK","QCLOCK2","QCSEC",
 "QCKEY","QCAUTH","QCSU","QCROOT","QCADMIN","QCDIAG","QCAT","QCDATA","QCECM",
 "QCRNDIS","QCADB","QCUSBCOMP","QCUSBMODE","QCDUAL","QCSER","QCPORT","QCDEV"]
cmds = ["AT$%s?" % b for b in base]

fd = os.open(dev, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
a = termios.tcgetattr(fd)
a[0]=0; a[1]=0; a[2]=termios.CS8|termios.CREAD|termios.CLOCAL; a[3]=0
a[4]=getattr(termios,'B%d'%baud); a[5]=a[4]
a[6][termios.VMIN]=0; a[6][termios.VTIME]=0
termios.tcsetattr(fd, termios.TCSANOW, a)
try: fcntl.ioctl(fd, 0x5416, struct.pack('I', 0x002|0x004))
except OSError as e: print("# DTR ioctl:", e)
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
for c in cmds:
    os.write(fd, c.encode()+b'\r')
    r = drain(300)
    t = r.decode('latin-1').replace('\r','').replace('\n',' | ').strip()
    if t and 'ERROR' not in t:
        print('%-24s -> %s' % (c, t))
os.close(fd)
