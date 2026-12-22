# 04 — DMSS entry and QDLOAD loader upload

## 1. Enter DMSS download mode
Send DIAG payload `0x3a` framed on interface 3 (endpoints `04/85`):

```
tx: 7e 3a <crc16> 7e
rx: 3a
```

Device immediately re-enumerates as **4 interfaces** (see `02-usb-modes.md`).
Control channel becomes `/dev/ttyUSB3` (endpoints `04/84`).

Tool: `tools/scripts/dmss_enter.py` (libusb) — log `logs/dmss_enter.log`.

## 2. Verify control channel
Raw HDLC over `/dev/ttyUSB3`, 115200 8N1:

| Cmd | Reply |
|---|---|
| `06` | `02` |
| `07` | `08 07 01 40 00 00 00 00` |

Tool: `tools/scripts/dmss_serial_one.py`.

## 3. Loader file
`tools/loaders/NPRG9x00p.bin` (public, qtools):

| Property | Value |
|---|---|
| Size | 247,260 bytes |
| SHA-256 | `f3a5ab660c64e2c7f6e1a8c26fe66671726e495f4298b85268b46a0616e2aae0` |
| Load address | `0x00100000` |
| Trailer | last 12 bytes: `ef be ad de` + chipset `0x00000002` + address `0x00100000` |
| Payload | first 247,248 bytes (trailer stripped) |

## 4. Upload — QDLOAD wire protocol
HDLC frame: `0x7e` + escaped(payload + CRC16/X25 LE) + `0x7e`.

| Op | Payload |
|---|---|
| NOP | `06` |
| Params | `07` |
| Load block | `0F` + addr BE32 + len BE16 + data |
| Execute | `05` + addr BE32 |
| Reset | `0A` |

Block size used: 1017 bytes. 244 blocks, each ACKed with `02`.
Upload ≈ 1.3 s at 115200.

Tool: `tools/scripts/qdload_py.py` — log `logs/qdload_upload.log`.

## 5. Result
After `EXEC 0x00100000` the device re-enumerates as **`1bbb:f000`**:

```
FOUND 1bbb:f000 topology: {0: [1, 129]}
```

Bind a tty:

```bash
sudo sh -c 'echo "1bbb f000" > /sys/bus/usb-serial/drivers/generic/new_id'
# -> /dev/ttyUSB0
```

## 6. Reset out of DMSS (if needed)
`0A` on the control channel → reply `02`, then the protocol returns to normal
mode. Log: `logs/dmss_reset.log`.
