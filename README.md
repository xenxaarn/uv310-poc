# Aleka UV310 (MDM9600) ARM926 RAM Loader Research

Notes, scripts, and a 68-byte ARMv5TE test applet for the Aleka UV310 4G USB dongle (Qualcomm MDM9600, AMSS/REX firmware).

## Requirements

- Linux with `python3`, `pyusb`, and `libusb`
- [`forth32/qtools`](https://github.com/forth32/qtools) (GPL-3.0) for `NPRG9x00p.bin` and `qcommand`/`qrflash`/`qwflash`

## Proof

A captured end-to-end run: enter DMSS mode, upload and EXEC the
MDM9600 loader, confirm the device re-enumerates as `1bbb:f000`, then
execute the ARMv5TE applet from RAM.

> **Result:** `Hello World from UV310 ARM RAM!`

### 1. Enter DMSS download mode

```console
$ sudo python3 tools/scripts/dmss_enter.py
normal topology: {0: [1, 129, 130], 1: [2, 131], 2: [3, 132], 3: [4, 133], 4: [5, 134]}
0x3a reply: 3a
waiting for 4-interface DMSS ...
DMSS topology: {0: [1, 129], 1: [2, 130], 2: [3, 131], 3: [4, 132]}
device: 1478 24576 bcdDevice 0x0
```

### 2. Upload and execute the loader

```console
$ sudo UV310_LOADER=./NPRG9x00p.bin python3 tools/scripts/qdload_py.py
loader bytes: 247260 sha256: f3a5ab660c64e2c7f6e1a8c26fe66671726e495f4298b85268b46a0616e2aae0
payload bytes: 247248 load address: 0x100000 blocks: 244
upload complete in 6.0s (13 retries)
sending EXEC 05 ...
exec reply: <none> []
waiting for 1bbb:f000 RAM loader ...
FOUND 1bbb:f000 topology: {0: [1, 129]}
```

<details>
<summary>Full loader upload log (244 blocks)</summary>

```text
06: 7e026ad37e ['02']
07: 0807014000000000deac7e ['0807014000000000']
  no ack for block 1, attempt 1/8
block 1: addr=0x100000 len=1017 reply=7e026ad37e frames=['02'] elapsed=0.2s
block 2: addr=0x1003f9 len=1017 reply=7e026ad37e frames=['02'] elapsed=0.2s
  no ack for block 3, attempt 1/8
block 3: addr=0x1007f2 len=1017 reply=7e026ad37e frames=['02'] elapsed=2.4s
  no ack for block 20, attempt 1/8
  no ack for block 38, attempt 1/8
block 50: addr=0x10c2a9 len=1017 reply=7e026ad37e frames=['02'] elapsed=3.1s
  no ack for block 83, attempt 1/8
  no ack for block 93, attempt 1/8
block 100: addr=0x11894b len=1017 reply=7e026ad37e frames=['02'] elapsed=3.8s
  no ack for block 144, attempt 1/8
  no ack for block 144, attempt 2/8
block 150: addr=0x124fed len=1017 reply=7e026ad37e frames=['02'] elapsed=4.5s
  no ack for block 173, attempt 1/8
block 200: addr=0x13168f len=1017 reply=7e026ad37e frames=['02'] elapsed=5.0s
  no ack for block 209, attempt 1/8
  no ack for block 209, attempt 2/8
  no ack for block 213, attempt 1/8
  no ack for block 219, attempt 1/8
block 244: addr=0x13c55b len=117 reply=7e026ad37e frames=['02'] elapsed=6.0s
```

</details>

### 3. Verify RAM-loader enumeration

```console
$ lsusb | grep 1bbb
Bus 002 Device 021: ID 1bbb:f000 T & A Mobile Phones Alcatel OneTouch (mass storage mode)
```

<details>
<summary>Full <code>lsusb</code> output</summary>

```text
Bus 002 Device 021: ID 1bbb:f000 T & A Mobile Phones Alcatel OneTouch (mass storage mode)
```

</details>

### 4. Execute the applet in RAM

```console
$ sudo python3 tools/scripts/hello-ram-live.py
```

```json
{
  "transport": "1bbb:f000 interface 0 OUT01 IN81",
  "flash_commands_sent": false,
  "hello_world_executed": true,
  "program_reply_hex": "1248656c6c6f20576f726c642066726f6d2055563331302041524d2052414d210a",
  "program_output": "Hello World from UV310 ARM RAM!\n"
}
```

<details>
<summary>Full JSON output (including <code>streaming_hello_hex</code>)</summary>

```json
{
  "transport": "1bbb:f000 interface 0 OUT01 IN81",
  "flash_commands_sent": false,
  "hello_world_executed": true,
  "streaming_hello_hex": "0251434f4d206661737420646f776e6c6f61642070726f746f636f6c2074617267030200040000000000000548594e495864008000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100000001000000010000000100001",
  "program_reply_hex": "1248656c6c6f20576f726c642066726f6d2055563331302041524d2052414d210a",
  "program_output": "Hello World from UV310 ARM RAM!\n"
}
```

</details>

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
