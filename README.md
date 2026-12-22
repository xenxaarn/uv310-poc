# Aleka UV310 (MDM9600) ARM926 RAM Loader Research

Notes, scripts, and a 68-byte ARMv5TE test applet for the Aleka UV310 4G USB dongle (Qualcomm MDM9600, AMSS/REX firmware).

## Requirements

- Linux with `python3`, `pyusb`, and `libusb`
- [`forth32/qtools`](https://github.com/forth32/qtools) (GPL-3.0) for `NPRG9x00p.bin` and `qcommand`/`qrflash`/`qwflash`

## Usage

```bash
# 1. Enter DMSS download mode (DIAG 0x3a)
sudo python3 tools/scripts/dmss_enter.py

# 2. Upload NPRG9x00p.bin and execute at 0x00100000 (enumerates as 1bbb:f000)
sudo UV310_LOADER=/path/to/NPRG9x00p.bin python3 tools/scripts/qdload_py.py

# 3. Run the ARMv5TE proof applet in RAM
sudo python3 tools/scripts/hello-ram-live.py
```

Recovery: unplug/replug to return to normal mode (`05c6:6000`), or run `sudo python3 tools/scripts/dmss_reset.py` from DMSS mode.

## Layout

- `docs/` - hardware notes, USB modes, NAND map, boot chain, and status
- `tools/applets/` - `hello-ram.S`, `hello-ram.bin`, `build_hello.py`
- `tools/scripts/` - Python helpers (`UV310_LOADER`, `UV310_APPLET`, `UV310_EVIDENCE_DIR` overrides)
- `logs/` - captured session logs

## Notes

- No proprietary firmware dumps, EFS/NV data, or upstream `qtools` binaries are included.
- Writing to `MIBIB`, `OSBL`, or `AMSS` can brick the device. For authorized research only.
