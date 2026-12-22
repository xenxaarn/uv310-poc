#!/usr/bin/env python3
"""Bulk read-only EFS dump of selected paths into a local directory."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from efs_client import EFS

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.getcwd(), "efs_dump")
PATHS = [
    "/etc", "/web", "/web/json", "/web/util", "/web/xml", "/web/lang",
    "/SyFi/brew/mod", "/nv", "/nvm", "/mmode", "/sd", "/pdp_profiles",
    "/sms", "/cert", "/client-cert", "/client-key", "/.efs_private",
]
SKIP_DIRS = {"/web/res"}  # images/jquery handled separately

def safe(p):
    return os.path.join(OUT, p.lstrip("/"))

def dump_dir(e, path, depth=0):
    if depth > 3 or path in SKIP_DIRS:
        return
    try:
        fd = e.opendir(path)
    except OSError as ex:
        print(f"!! opendir {path}: {ex}")
        return
    try:
        rows = list(e.readdir(fd))
    finally:
        e.closedir(fd)
    for name, kind, mode, size in rows:
        full = path.rstrip("/") + "/" + name
        if kind == 1:
            dump_dir(e, full, depth + 1)
            continue
        if size > 8 * 1024 * 1024:
            print(f"skip large {full} {size}")
            continue
        dst = safe(full)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        try:
            fd = e.open(full)
            data = b""
            off = 0
            while len(data) < size:
                chunk = e.read(fd, off, min(1024, size - len(data)))
                if not chunk:
                    break
                data += chunk
                off += len(chunk)
            e.close_file(fd)
            with open(dst, "wb") as f:
                f.write(data)
            print(f"OK {full} {len(data)}/{size}")
        except Exception as ex:
            print(f"!! read {full}: {ex}")

e = EFS()
try:
    for p in PATHS:
        dump_dir(e, p)
finally:
    e.close()
