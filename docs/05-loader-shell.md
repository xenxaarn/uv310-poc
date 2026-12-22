# 05 — Interactive loader shell (`qcommand`)

With the RAM loader running (`1bbb:f000`) and `/dev/ttyUSB0` bound, `qcommand`
gives a command interface directly into the bootloader's own routines.

```bash
sudo tools/bin/qcommand -p /dev/ttyUSB0 -i
# -i  run HELLO first (initialises loader config)
# -c "cmd"  run one command and exit
# -e  suppress 7E prefix
# -f  disable HDLC framing
```

## HELLO response (real)
```
Версия HELLO-протокола: 3
Чипсет: MDM9x00
Базовый адрес NAND-контроллера: 81200000
Флеш-память: Hynix HYNIX, NAND 128MiB 1,8V 8-bit
Размер сектора: 512 байт
Размер страницы: 2048 байт (4 секторов)
Число страниц в блоке: 64
Размер OOB: 64 байт
Тип ECC: R-S, 4 бит
Размер ЕСС: 10 байт
Размер spare: 5 байт
Положение маркера дефектных блоков: user+1d1
Общий размер флеш-памяти = 1024 блоков (128 MB)
```

## Commands
| Cmd | Meaning |
|---|---|
| `h` | help |
| `c nn nn ...` | build and send a raw command packet from bytes |
| `@ file` | send a command packet from a file |
| `d adr [len]` | **dump memory** at address (hex), default length `0x200` |
| `m adr word ...` | **write words** to memory |
| `r block page sect` | read a NAND sector into the sector buffer and dump it |
| `s` | dump the NAND sector buffer |
| `n` | dump NAND controller registers |
| `k` | decode NAND config registers |
| `i [s]` | run HELLO again (`s` = skip config) |
| `f [0/1]` | HDLC on/off |
| `x` | exit |

## Proven observations
- `d 0 40` returns live RAM:
  ```
  00000000: 00 00 00 00 03 00 00 00 00 00 00 00 81 00 00 08
  00000010: 00 00 00 10 00 00 00 00 00 00 00 80 80 00 00 00
  00000020: 00 00 00 12 00 00 00 00 00 00 40 00 00 00 00 00
  00000030: 00 00 80 01 00 00 00 00 00 80 00 00 00 80 00 00
  ```
- `r 0 0 0` reads NAND block 0, page 0, sector 0 (data + ECC area).

## Underlying applet protocol
`qrmem`/`qcommand` build command packets of the form:

```
11 00 <applet>
```

and `send_cmd_massdata()` expects `blklen + 4` response bytes. `memread`
applet offsets: address `0x2E`, length `0x32`; `memwrite`: address `0x32`,
length `0x36`, data `0x3A`.

This is the same `0x11 0x00` exec mechanism used to run our own ARM applet.
