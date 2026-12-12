# zwa2flash

Scripts used on the Kali scratch box to reflash a Home Assistant Connect ZWA-2
to controller firmware and to drive it as a Z-Wave sniffer, mirroring
home-assistant/zwa2-toolbox.

- flash.mjs  - probe the bootloader and write a .gbl (usage: node flash.mjs <port> probe|flash <file.gbl>)
- bl.mjs, check.mjs - bootloader and post-flash checks
- raw*.mjs, zn*.mjs - raw serial and zniffer experiments

The controller firmware blob (zwa2_controller_1.2.0.gbl, 146 KB) is vendor
binary and is deliberately not committed; download it from the upstream
zwa2-toolbox release. node_modules and the bundled Node tarball are ignored too.
- xmodem_gbl.py - upload a .gbl straight through the Gecko bootloader menu (115200, XMODEM-CRC; optional --erase-nvm, then run). Use it when zwave-js cannot see the bootloader. Get there with the bridge command-mode "RE" reset.
