# 02 — USB modes and topologies

All endpoints are bulk unless noted.

## Normal mode — `05c6:6000`
| IF | Endpoints | Role |
|---|---|---|
| 0 | `01 OUT / 81 IN / 82 IN` | QMI/DIAG composite |
| 1 | `02 OUT / 83 IN` | **AT command port** (`/dev/ttyUSB1`) |
| 2 | `03 OUT / 84 IN` | second AT/NMEA |
| 3 | `04 OUT / 85 IN` | **DIAG** (`/dev/ttyUSB3`) |
| 4 | `05 OUT / 86 IN` | mass storage (ZeroCD, 0 bytes when normal) |

Linux binds `option` to IF0-3 → `/dev/ttyUSB0..3`.

## DMSS download mode — `05c6:6000` (same PID, 4 interfaces)
Entered by sending DIAG payload `0x3a` on interface 3.

| IF | Endpoints |
|---|---|
| 0 | `01 / 81` |
| 1 | `02 / 82` |
| 2 | `03 / 83` |
| 3 | `04 / 84` ← QDLOAD control |

`/dev/ttyUSB3` answers the QDLOAD HDLC handshake:
- `06` → `02`
- `07` → `08 07 01 40 00 00 00 00`

## CD-ROM mode — `05c6:f000`
ZeroCD mass storage, 15,052,800-byte read-only ISO (Windows dashboard/drivers).
Ejecting the drive triggers a switch back to normal mode.

## RAM loader mode — `1bbb:f000`
| IF | Endpoints | Role |
|---|---|---|
| 0 | `01 OUT / 81 IN` | QDLOAD streaming + `0x11` applet EXEC |

Product `Mobile Broad Band`, manufacturer `USBModem`. No tty by default; bind
`usbserial_generic` to get `/dev/ttyUSB0`.
