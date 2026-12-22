#!/usr/bin/env python3
# Read-only recon of the dongle panel while associated to its AP.
import urllib.request, urllib.parse, http.cookiejar, re, os, sys, ssl

import tempfile; D = os.path.join(tempfile.gettempdir(), "uv310_ui")
os.makedirs(D, exist_ok=True)
BASE = "http://192.168.100.1"
cj = http.cookiejar.CookieJar()
ctx = ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj), urllib.request.HTTPSHandler(context=ctx))
opener.addheaders = [("User-Agent","Mozilla/5.0 (X11; Linux x86_64)")]

def get(path, name, data=None, timeout=6):
    url = BASE + path
    try:
        req = urllib.request.Request(url, data=data)
        r = opener.open(req, timeout=timeout)
        body = r.read(2_000_000)
        hdrs = dict(r.headers)
        open(os.path.join(D, name), "wb").write(body)
        print(f"GET {path} -> {r.status} len={len(body)} server={hdrs.get('Server','')} ct={hdrs.get('Content-Type','')}")
        return body, hdrs
    except Exception as e:
        print(f"GET {path} -> ERR {e}")
        return b"", {}

# 1) landing page
body, hdrs = get("/", "root.html")
txt = body.decode("utf-8","ignore")

# 2) forms / inputs / links / scripts
print("\n--- forms ---")
for m in re.finditer(r"<form[^>]*>", txt, re.I): print(m.group(0)[:300])
print("--- inputs ---")
for m in re.finditer(r"<input[^>]*>", txt, re.I): print(m.group(0)[:300])
print("--- scripts/links ---")
for m in re.finditer(r'(?:src|href)="([^"]+)"', txt, re.I):
    print(m.group(1))
print("--- title ---")
m = re.search(r"<title[^>]*>(.*?)</title>", txt, re.I|re.S)
print(m.group(1).strip() if m else "(none)")

# 3) generic admin/admin form submission (first form with a password input)
action = None; method = "post"; names = []
fm = re.search(r"<form([^>]*)>(.*?)</form>", txt, re.I|re.S)
if fm:
    fattrs = fm.group(1)
    fa = re.search(r'action="([^"]*)"', fattrs, re.I)
    action = fa.group(1) if fa else "/"
    fmeth = re.search(r'method="([^"]*)"', fattrs, re.I)
    method = (fmeth.group(1).lower() if fmeth else "get")
    for im in re.finditer(r"<input([^>]*)>", fm.group(2), re.I):
        ia = im.group(1)
        nm = re.search(r'name="([^"]*)"', ia, re.I)
        ty = re.search(r'type="([^"]*)"', ia, re.I)
        if nm:
            names.append((nm.group(1), (ty.group(1) if ty else "text").lower()))
    print(f"\n--- login form: action={action} method={method} fields={names} ---")
    data = {}
    for n, t in names:
        if "pass" in n.lower() or t == "password": data[n] = "admin"
        elif "user" in n.lower() or "name" in n.lower(): data[n] = "admin"
        elif t == "submit": data[n] = "Login"
    q = urllib.parse.urlencode(data).encode()
    if method == "post":
        b, h = get(action, "login_resp.html", data=q)
    else:
        b, h = get(action + ("&" if "?" in action else "?") + q.decode(), "login_resp.html")
    print("cookies:", [c.name + "=" + c.value for c in cj])
else:
    print("\n(no form found on landing page)")

# 4) common endpoints worth knowing about
for p, n in [("/login.html","login.html"),("/index.html","index2.html"),
             ("/cgi-bin/luci","luci.html"),("/goform/login","goform_login.html"),
             ("/reqproc/proc_get?cmd=status","reqproc.html"),
             ("/cgi-bin/webproc","webproc.html"),("/debug","debug.html"),
             ("/system.html","system.html"),("/api/login","api_login.html"),
             ("/favicon.ico","favicon.ico")]:
    get(p, n)

print("\n--- cookie jar ---")
for c in cj: print(c.name, c.value)
