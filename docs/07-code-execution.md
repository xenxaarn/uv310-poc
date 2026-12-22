# 07 — ARM926 code execution proof

## Result
A hand-written 68-byte ARMv5TE applet executed in modem RAM and returned data to
the host over the loader's USB pipe.

Observed reply: `Hello World from UV310 ARM RAM!`

Evidence: `logs/hello_ram_live.log`

```json
{
  "transport": "1bbb:f000 interface 0 OUT01 IN81",
  "flash_commands_sent": false,
  "hello_world_executed": true
}
```

## Applet
`tools/applets/hello-ram.bin` — 68 bytes, SHA-256
`5f03e8cc08877b82919123b3a94126967a9c415f43b8cab9a270fae7d8d14b58`.

ABI (qtools loader EXEC convention):
- `R0` = code pointer
- `R1` = reply buffer
- `R4` = reply length on return

The applet only copies a string into the supplied reply buffer; it performs no
flash or MMIO access. Source: `tools/applets/hello-ram.S`.

## Transport / sequence
1. Device is `1bbb:f000`, interface 0 (`01 OUT / 81 IN`).
2. Send streaming greeting:
   `02 "QCOM fast download protocol host" 03 …`
3. Send EXEC packet: `11 00 <68-byte applet>`.
4. Read back the reply buffer; string appears verbatim.

Tool: `tools/scripts/hello-ram-live.py`.

## What this gives us
- Arbitrary ARM code runs on the application processor at any time while the
  loader is resident.
- Combined with the loader shell, we can read RAM, write RAM, and read/write
  NAND sectors — i.e. full platform control short of a Linux userspace.

## Limits
- The applet runs in the loader's context (supervisor mode with MMU probably off
  or loader page tables). It is not a process and has no syscalls — there is no
  OS underneath.
- To persist code across reboot you must place it in a flash partition and have
  the boot chain load it (see `docs/08`).
