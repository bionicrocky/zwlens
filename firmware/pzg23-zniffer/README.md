# Z-Wave Zniffer firmware for the SONOFF PZG23

This folder holds the port of [AlCalzone/nc-zwave-zniffer](https://github.com/AlCalzone/nc-zwave-zniffer) (branch `sisdk-2024.12.2`, commit `3922ce7`, the ZWA-2 Zniffer 1.1.0 source) to the SONOFF Dongle PZG23. It turns the stick into a raw-RF Zniffer that SeeWave's "Zniffer stick" source can read.

**Status (2026-12-15):** it builds and is reproducible, but **the PZG23 bootloader refuses it**. On the first XMODEM block, Gecko Bootloader v3.00.01 replied `Serial upload aborted` / `file error 0x4F` and cancelled. Block 1 holds only the GBL header and application tag, which differ from SONOFF's file mainly in the *signed* flag. This is consistent with the bootloader enforcing signed upgrades (SONOFF's key). Nothing was written: the stick still runs stock 7.23 (Serial API answered after `run`), and it was returned to the HomeAssistant VM.

**Signature bypass attempt (2026-12-15, Rocky's own stick, personal use).** I re-made the GBL signed with a throwaway ECDSA-P256 key (`commander gbl create --sign`), so its header and tag layout match SONOFF's exactly.
- The bootloader accepted the header and took all 948 data blocks, then cancelled at the end-of-file signature check.
- After that, `run` stayed in the bootloader. The app region is no longer valid (the Gecko bootloader doesn't commit or boot an image whose signature fails), and neither our image nor stock booted.
- Restoring SONOFF stock 7.23.1 through the same menu gave "Serial upload complete", and the Serial API answered `Z-Wave 7.23`.

Conclusion: the upload path can't load third-party firmware onto this stick without SONOFF's signing key. The only routes left touch the debug interface or the bootloader itself, and those are out of scope here. Use a second ZWA-2 for a dedicated Zniffer.

This PZG23 bootloader menu has no "erase nvm" option (`1. upload gbl / 2. run / 3. ebl info`). The DTR/RTS entry (`--dtr-rts`) works.

## What changed from the ZWA-2 build

The full diff is in `0001-SONOFF-PZG23-board-variant.patch`.

| Setting | ZWA-2 | PZG23 | Source |
|---|---|---|---|
| Zniffer UART (USART0) TX | PA8 | **PC1** | SONOFF controller 7.23.1: the 6-byte `zpal_uart_config_ext` returned to `zpal_uart_init` holds `01 02 00 02 02 00`, which means TX pin 1 / port C and RX pin 2 / port C |
| Zniffer UART (USART0) RX | PA7 | **PC2** | as above. These are also the Silabs ZG23 defaults (`hal-config.h` PORTIO_USART0) |
| HFXO CTUNE default | 140 | **100** | SONOFF controller 8.0.0 `sl_device_init_hfxo`: `cmp r5,#255; it hi; movhi r5,#100`. 7.23.1 used 106. A CTUNE value programmed in the chip's manufacturing token overrides this default in both builds |
| GBL | signed and encrypted with the ZWA-2 vendor keys | **LZMA only, unsigned, unencrypted** | the ZWA-2 keys mean nothing to the PZG23 bootloader |

These stay the same:
- 115200 baud
- app start 0x08006000 (the same as SONOFF's images)
- OPN component `EFR32ZG23A020F512GM40`
- PA config
- region handling

The LED, WS2812 and EUSART1 pins are defined only for the ZWA-2, and no code in this app uses them.

## Build

1. Install the toolchain with `~/silabs/env.sh` on Kali: Simplicity SDK 2024.12.2, slc-cli 5.11, Commander CLI 1v26, Arm GCC 12.2.Rel1, JDK 21 and Node 22.
2. slc-cli and Commander must be downloaded by hand from silabs.com, because they need a login.
3. Run the build:

```bash
firmware/pzg23-zniffer/build.sh      # WORK=~/pzg23-fw by default; output in $WORK/out
```

Reproducibility:
- The unmodified checkout builds a hex that is byte-identical to the published ZWA-2 Zniffer 1.1.0 (sha256 `453a30a4…981d`).
- The PZG23 build produces these from both a fresh clone and the working tree:
  - `pzg23_zniffer.gbl` sha256 `1d3ff743…7a60`, 121,276 bytes
  - `pzg23_zniffer.hex` sha256 `07dafd3a…7230`, app region 0x08006000–0x08033340

## Signing risk

SONOFF's own GBLs are **signed** (ECDSA-P256 tag, header type 0x100) but **not encrypted**. The apps inside them carry `signatureType = 0`, so secure boot of the application is off.

Whether the PZG23 bootloader (Gecko Bootloader 3.00.01) *requires* a signed GBL is unknown. SONOFF's FAQ says the stick only accepts SONOFF firmware.

- **If the bootloader enforces signatures:** it rejects our unsigned GBL when it parses the header, before writing the app. The upload stops with an error, the stock firmware stays, and the only cost is a power-cycle. Then no third-party firmware can go on this stick without SONOFF's key, and a second ZWA-2 is the way to get a Zniffer.
- **If it doesn't enforce them:** the image is accepted and boots. The bootloader region is never written, so rollback always remains possible.

## Flash procedure (only with Rocky's OK)

The stick lives in the HomeAssistant VM, and the Unraid pin script re-attaches it there every 2 minutes. The steps below hand it to Kali for the flash, then give it back.

1. Stop the pin script from claiming the PZG23. On .151, remove `7896cba2688cf01197ac26b9d9065118` from `SERIALS` in `/boot/config/usb-pin/ha-usb-pin.sh`, keeping a dated backup.
2. Stop anything in HA that has the PZG23 open. Z-Wave JS uses the ZWA-2 and is unaffected. SeeWave must not be on the Zniffer source.
3. Move the stick:
   1. `virsh detach-device HomeAssistant <hostdev bus/dev> --live --config`
   2. `virsh attach-device KALI <same> --live`
4. On Kali, check that the bootloader answers. This uploads nothing:
   `python3 tools/zwa2flash/xmodem_gbl.py /dev/serial/by-id/usb-SONOFF_SONOFF_ZWave_Dongle-PZG23_7896cba2688cf01197ac26b9d9065118-if00-port0 --menu-only --dtr-rts`
5. Flash:
   `python3 tools/zwa2flash/xmodem_gbl.py <same port> ~/pzg23-fw/out/pzg23_zniffer.gbl --dtr-rts`
6. Verify by opening the port with SeeWave's Zniffer source on Kali. Frames from the Qolsys and the locks should appear.
7. Give the stick back to HA:
   1. Detach it from KALI.
   2. Restore the serial in `SERIALS`.
   3. Let the pin script re-attach it.
   4. Switch SeeWave to "Zniffer stick (raw RF)".

## Rollback

Put the stock controller firmware back. Use the same port and the same DTR/RTS bootloader entry:

```bash
python3 tools/zwa2flash/xmodem_gbl.py <port> ~/pzg23-fw/out/donglepzg23_zg23_controller_stable_7.23.1_115200.gbl --dtr-rts --erase-nvm
```

The stock file has sha256 `72392a07…d5f3` and comes from SONOFF's dongle-flasher manifest.

If the DTR/RTS entry fails, SONOFF's web flasher (dongle.sonoff.tech) uses the same sequence and also works from a browser.
