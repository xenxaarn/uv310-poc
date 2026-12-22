# 06 — NAND geometry and flash map

## Geometry (from loader HELLO)
| Property | Value |
|---|---|
| Part | Hynix, NAND 128 MiB, 1.8 V, 8-bit |
| Total blocks | 1024 |
| Block size | 128 KiB (64 pages × 2048 B) |
| Page | 2048 B (4 × 512 B sectors) |
| OOB / page | 64 B |
| ECC | Reed–Solomon, 4-bit |
| ECC bytes | 10 |
| Spare | 5 B |
| Bad-block marker | `user + 0x1d1` |
| NAND controller base | `0x81200000` |

> Note: `qcio.c` defaults to `0x1b400000`; HELLO reports **`0x81200000`** for
> this device. qtools uses the HELLO value at runtime.

## Partition table (v3, read from flash — `logs/flash_partition_table.log`)
`start`/`size` are in **128 KiB blocks**.

| # | Start | Size | Blocks | Name |
|---|---|---|---|---|
| 00 | 0x000 | 0x00a | 10 | `0:MIBIB` |
| 01 | 0x00a | 0x006 | 6 | `0:SIM_SECURE` |
| 02 | 0x010 | 0x003 | 3 | `0:FSBL` |
| 03 | 0x013 | 0x005 | 5 | `0:OSBL` |
| 04 | 0x018 | 0x01b | 27 | `0:AMSS` |
| 05 | 0x033 | 0x01b | 27 | `0:DSP1` |
| 06 | 0x04e | 0x125 | 293 | `0:DSP2` |
| 07 | 0x173 | 0x01b | 27 | `0:FTL` (LNX) |
| 08 | 0x18e | 0x210 | 528 | `0:EFS2QDSP` |
| 09 | 0x39e | 0x062 | 98 | `0:EFS2` |

Total = 1024 blocks = 128 MiB — the table exactly covers the die.

## First-block content notes
- **Block 0x00 (MIBIB)**: contains the partition table names and substantial ARM
  code (`load_osbl_img`), i.e. the PBL image lives at the front of flash.
  Bytes `0x3000+` decode as ARM (`00 20 a0 e1 00 30 a0 e1 …`).
- **Block 0x10 (FSBL)**: build path string
  `F:\UV310_UFI_7.3.5\modem_proc\core\bsp\bootloaders\fsbl\build\FSBL_SCAQWAZM.mbn`.
- **Block 0x18 (AMSS)**: starts with ELF magic `7F 45 4C 46` (ELF32, little-endian,
  ARM) — AMSS is shipped as an ELF image, not a raw binary.

## Reading a partition
```bash
tools/bin/qrflash -p /dev/ttyUSB0 -m                          # table
tools/bin/qrflash -p /dev/ttyUSB0 -b 0x18 -l 1 -x -o amss.bin  # 1 block, data+OOB
tools/bin/qrflash -p /dev/ttyUSB0 -b 0 -l 10  -x -o mibib.bin  # whole MIBIB
```
`-x` = include OOB; `-u*` controls bad-block handling.

### Full-die raw dump (data + OOB/ECC)
```bash
sudo tools/bin/qrflash -p /dev/ttyUSB0 -b 0 -l 1024 -e -x -u i \
     -o firmware/UV310_full_nand_raw.bin
```
- `-l 1024` = all blocks (128 MiB)
- `-x` = 2112 bytes/page (2048 data + 64 OOB) → output
  138,412,032 bytes
- `-e` = **do not attempt ECC correction**; required because erased/blank
  pages have invalid ECC and would otherwise report "uncorrectable read error"
  and abort the write-out
- `-u i` = ignore bad-block markers (dump everything)
- Speed ≈ 0.9 s/block → ~16 minutes for the whole die

> Why `-e`: many pages in `SIM_SECURE`/`FSBL` headers are erased (`0xFF`) and
> carry no valid ECC. With correction on, `qrflash` logs
> `некорректируемая ошибка чтения` and skips producing the file. `-e` gives the
> exact raw bytes. ECC is recomputed by hardware on write, so a raw backup is
> still restorable.

### ECC-corrected data-only read (per partition)
For partitions that are fully programmed, omit `-e -x` to get corrected 512-byte
sectors (e.g. `-f 4 -o amss.bin`).
