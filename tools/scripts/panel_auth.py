#!/usr/bin/env python3
import urllib.request, urllib.parse, http.cookiejar, re, os, time, random, sys, ssl

import tempfile; D=os.path.join(tempfile.gettempdir(),"uv310_ui2"); os.makedirs(D,exist_ok=True)
BASE="http://192.168.100.1"
cj=http.cookiejar.CookieJar()
op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
op.addheaders=[("User-Agent","Mozilla/5.0"),("Referer",BASE+"/")]

def req(path, data=None, name=None, timeout=6):
    url=BASE+path
    try:
        r=op.open(urllib.request.Request(url,data=data),timeout=timeout)
        b=r.read(3_000_000); st=r.status; hd=dict(r.headers); final=r.geturl()
        if name: open(os.path.join(D,name),"wb").write(b)
        print(f"{'POST' if data else 'GET '} {path} -> {st} len={len(b)} final={final}")
        return b,st
    except urllib.error.HTTPError as e:
        b=e.read(); st=e.code
        if name: open(os.path.join(D,name),"wb").write(b)
        print(f"{'POST' if data else 'GET '} {path} -> HTTP {st} len={len(b)}")
        return b,st
    except Exception as e:
        print(f"{'POST' if data else 'GET '} {path} -> ERR {e}")
        return b"",0

# --- login ---
req("/","","login_page.html")
t=str(int(time.time()*1000)); luck=str(int(time.time()*1000)+random.randint(0,999999))
cj.set_cookie(http.cookiejar.Cookie(0,"lucknum",luck,None,False,"192.168.100.1",True,False,"/",True,False,None,False,None,None,{}))
form=urllib.parse.urlencode({"goformId":"LOGIN_NEW","lucknum":luck,"systemDate":t,"save_login":"","user":"admin","psw":"admin"}).encode()
b,st=req("/goform/goform_process",form,"login_post.html")
print("LOGIN RESPONSE:",b[:300])
ok = b"login.asp" not in b
print("LOGIN OK?" , ok)
print("cookies:",[(c.name,c.value) for c in cj])

# --- crawl ---
pages=["/home.asp","/index.asp","/main.asp","/status.asp","/network.asp","/wifi.asp",
 "/settings.asp","/advanced.asp","/system.asp","/sms.asp","/debug.asp","/log.asp",
 "/update.asp","/firmware.asp","/help.asp","/menu.asp","/top.asp","/left.asp",
 "/bottom.asp","/frame.asp","/login.asp","/logout.asp","/device.asp","/apn.asp",
 "/dhcp.asp","/firewall.asp","/port.asp","/statistics.asp","/info.asp","/about.asp"]
seen=set(); to_fetch=set(pages)
fetched=0
while to_fetch and fetched<60:
    p=to_fetch.pop()
    if p in seen: continue
    seen.add(p)
    n=p.strip("/").replace("/","_") or "root"
    b,st=req(p,None,n)
    fetched+=1
    if st!=200 or not b: continue
    txt=b.decode("utf-8","ignore")
    for m in re.finditer(r'(?:src|href)\s*=\s*["\']([^"\']+)["\']',txt,re.I):
        u=m.group(1).split("?")[0]
        if u.startswith(("http","//","#","javascript:","mailto:")): continue
        if u.startswith("/"): up=u
        else: up="/"+u
        if up.lower().endswith((".js",".asp",".html",".htm",".cgi")) and up not in seen:
            to_fetch.add(up)
    for m in re.finditer(r"(?:location\.href|openPage|url)\s*[=:]\s*['\"]([^'\"]+)['\"]",txt):
        u=m.group(1).split("?")[0]
        if u.endswith((".asp",".html",".cgi")) and not u.startswith("http"):
            to_fetch.add("/"+u.lstrip("/"))

print("\n=== unique goformIds ===")
ids=set()
for f in os.listdir(D):
    try: t=open(os.path.join(D,f),"r",errors="ignore").read()
    except: continue
    for m in re.finditer(r"goformId['\"]?\s*[:=]\s*['\"]([A-Z0-9_]+)['\"]",t): ids.add(m.group(1))
    for m in re.finditer(r"goformId=([A-Z0-9_]+)",t): ids.add(m.group(1))
for i in sorted(ids): print(i)
print("\n=== files ===")
for f in sorted(os.listdir(D)): print(f, os.path.getsize(os.path.join(D,f)))
