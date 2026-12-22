#!/usr/bin/env python3
import urllib.request, urllib.parse, http.cookiejar, time, random, os

import tempfile; D=os.path.join(tempfile.gettempdir(),"uv310_ui4"); os.makedirs(D,exist_ok=True)
BASE="http://192.168.100.1"
cj=http.cookiejar.CookieJar()
op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
op.addheaders=[("User-Agent","Mozilla/5.0")]

class NoRedir(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**k): return None
nr=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj),NoRedir)

def login():
    t=str(int(time.time()*1000)); luck=str(int(time.time()*1000)+random.randint(0,999999))
    cj.set_cookie(http.cookiejar.Cookie(0,"lucknum",luck,None,False,"192.168.100.1",True,False,"/",True,False,None,False,None,None,{}))
    f=urllib.parse.urlencode({"goformId":"LOGIN_NEW","lucknum":luck,"systemDate":t,"save_login":"","user":"admin","psw":"admin"}).encode()
    try: op.open(BASE+"/goform/goform_process",f,timeout=8).read()
    except Exception as e: print("login err",e)
    return luck

L=login()
print("lucknum",L)

def post(gid, extra):
    body=("goformId=%s&lucknum_%s=%s&%s"%(gid,gid,L,extra)).encode()
    try:
        r=nr.open(BASE+"/goform/goform_process",body,timeout=8)
        print(f"{gid:22s} -> {r.status} loc={r.headers.get('Location')} len={len(r.read())}")
    except urllib.error.HTTPError as e:
        print(f"{gid:22s} -> {e.code} loc={e.headers.get('Location')}")
    except Exception as e:
        print(f"{gid:22s} -> ERR {e}")

print("=== handler redirects (no-op values) ===")
post("LOGOUT","")
post("SET_LANGUAGE","language=en")
post("DATA_STATISTICS_CLEAR","action_flag=ALL")
post("NET_CONNECT","dial_mode=auto_dial&action=connect&wan_conn_which_page=wan_operation")
post("WIFI_SLEEP","sleep_mode=0&sleep_time=-1")
post("NET_SELECT_NEW","net_select=Automatic&net_select_mdoe=Automatic")
post("DHCP_SET","lanIp=192.168.100.1&lanNetmask=255.255.255.0&dhcpStart=192.168.100.100&dhcpEnd=192.168.100.200&dhcpLease=24&lanDhcpType=SERVER")
post("WIFI_BASIC","wirelessmode=0&ssid=4G UFI_EFE&broadcastssid=1&channel=6&Allow_MAX_STAs=8")
post("WIFI_SECURITY","security_shared_mode=WPAPSKWPA2PSK&cipher=2&wep_default_key=0&wep_key_1=&wep_key_2=&wep_key_3=&wep_key_4=&WEP1Select=0&WEP2Select=1&WEP3Select=1&WEP4Select=1&passphrase=1234567890")
post("USER_MODIFY","current_passwd=admin&admpass=admin&adm_confirm_pass=admin")

print("=== directories / hidden pages ===")
paths=[]
for d in ["adm","air_network","wifi","system","debug","log","xml","json","util","lang","res","cgi-bin","goform","asp","web","html","sys","tmp"]:
    paths.append("/"+d+"/")
pages=["adm/statistics.asp","adm/index.asp","adm/login.asp","adm/system.asp","adm/debug.asp",
 "adm/upgrade.asp","adm/firmware.asp","adm/log.asp","adm/at.asp","adm/sms.asp","adm/apn.asp",
 "adm/network.asp","adm/wifi.asp","adm/password.asp","adm/backup.asp","adm/restore.asp","adm/usb.asp",
 "air_network/pppconnect.asp","air_network/network.asp","air_network/status.asp","air_network/at.asp",
 "air_network/debug.asp","air_network/sim.asp","air_network/sms.asp","air_network/apn.asp",
 "air_network/band.asp","air_network/scan.asp","air_network/index.asp","air_network/usb.asp",
 "wifi/profile.asp","wifi/security.asp","wifi/standby.asp","wifi/station.asp","wifi/index.asp",
 "system/upgrade.asp","system/backup.asp","system/log.asp","system/debug.asp","system/index.asp",
 "debug.asp","log.asp","upgrade.asp","firmware.asp","backup.asp","restore.asp","at.asp",
 "atcmd.asp","telnet.asp","adb.asp","usb.asp","diag.asp","debug/index.asp","adm/atcmd.asp"]
paths += ["/"+p for p in pages]
for p in paths:
    try:
        r=op.open(BASE+p,timeout=5); b=r.read(200000)
        if r.status==200 and len(b)>0:
            print(f"{p:34s} -> 200 len={len(b)}")
            if p.endswith("/") or b"Index of" in b or b"<a href" in b[:2000]:
                open(os.path.join(D,p.strip("/").replace("/","_")+".html"),"wb").write(b)
            if len(b)>400:
                open(os.path.join(D,p.strip("/").replace("/","_")+".html"),"wb").write(b)
    except urllib.error.HTTPError as e:
        pass
    except Exception as e:
        pass
print("done")
