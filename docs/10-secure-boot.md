# 10 — Boot chain and secure-boot evidence

## Chain
```
PBL (in MIBIB partition, flash)  →  OSBL (flash)  →  AMSS (flash, ELF)  →  REX
FSBL partitions exists but is a DUMMY on this build.
```

## Build tree (from strings in flash)
All images carry the original build path:
```
F:\UV310_UFI_7.3.5\modem_proc\core\boot\secboot2\...
```
PBL (MIBIB) references `dbl_auth.c`, `auth_image`,
`boot_auth_if.c`, `dbl_loader.c`, `dbl_parser.c`.
OSBL references `auth_amss_image`, `auth_qdsps_hash`,
`boot_sec_elf_loader.c`, and hash algorithm IDs:
```
07 0000 SHA1
07 0001 SHA256
```

## Images
| Partition | First bytes | Format |
|---|---|---|
| MIBIB (PBL) | `aa73ee55 dbbd5ee3 03000000 0a000000` | table header + PBL ARM code |
| FSBL | `df23c16f c7effd60` + `FF…` | **Dummy** (`Dummy file created …`) |
| OSBL | `fd1cba6c e9cbd268` + `FF…`, MBN @ `0x800` | MBN v3, raw ARM code |
| AMSS | `7f454c46` | **ELF32 ARM**, entry `0x100000`, 13 phdrs |
| DSP1 | `7f454c46` | ELF32 ARM |

## OSBL MBN header (at partition offset `0x800`)
```
image_id            = 0x0b
header_version      = 3
image_src           = 0
image_dest_ptr      = 0x00008000
image_size          = 0x000698b8
code_size           = 0x000698b8
signature_ptr       = 0x000718b8
signature_size      = 0        <-- no signature
cert_chain_ptr      = 0x000718b8
cert_chain_size     = 0        <-- no certificate chain
```
Bytes from `0x718b8` to end of partition are all `0xFF` — **nothing is appended**.

## AMSS
Plain ELF32/ARM, not stripped (REX C++ symbols present, e.g.
`clist_t::add_tcb`). 13 program headers; load segments include
`0x100000`-based code, `0xf0000000`, `0xb0000000`, `0x1c4000`, `0x20000000`.

## Interpretation
- The **authorization code exists** (PBL `dbl_auth` / OSBL `auth_amss_image`).
- But the shipped OSBL carries **no signature and no cert chain**, and the
  partition has no trailing hash blob.
- The 8-byte prefix at offset 0 of FSBL/OSBL (`df23c16f…`, `fd1cba6c…`) does not
  match MD5/SHA1/SHA256 of the image. It is not a simple image hash; treat it as
  unknown metadata until proven otherwise.
- Conclusion: **boot authentication is very likely not enforced on this unit**
  (common on operator/OEM MDM9x00 builds where secure boot fuses were never
  programmed). This is promising but **not yet proven** — the only proof is to
  write a modified-but-benign image and see if it still boots.

## Risk
A wrong write to MIBIB/OSBL/AMSS can hard-brick (PBL is the only recovery, and it
depends on a valid MIBIB). Do not attempt until:
1. A complete verified raw backup exists (in progress), and
2. The write path itself is proven by writing back identical bytes.
