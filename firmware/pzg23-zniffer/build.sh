#!/bin/bash
# Build the Z-Wave Zniffer firmware for the SONOFF PZG23 (EFR32ZG23) on Linux.
# Needs: ~/silabs/env.sh (Simplicity SDK 2024.12.2, slc-cli, Commander CLI, Arm GCC 12.2, JDK 21, Node).
# slc_cli_linux.zip and SimplicityCommander-Linux.zip need a silabs.com login; fetch them by hand.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
WORK=${WORK:-$HOME/pzg23-fw}
SRC=$WORK/nc-zwave-zniffer
source "$HOME/silabs/env.sh"
if [ ! -d "$SRC" ]; then
  git clone -b sisdk-2024.12.2 https://github.com/AlCalzone/nc-zwave-zniffer.git "$SRC"
  git -C "$SRC" checkout 3922ce7
fi
cd "$SRC"
git apply --check "$HERE/0001-SONOFF-PZG23-board-variant.patch" 2>/dev/null && git apply "$HERE/0001-SONOFF-PZG23-board-variant.patch"
grep -q "ZNIFFER_TX_PIN *1" config/zniffer_config.h || { echo "PZG23 patch not applied"; exit 1; }
tools/build.sh
mkdir -p "$WORK/out"
cp artifact/pzg23_zniffer.gbl "$WORK/out/"
cp build/release/nc_controller_zniffer.hex "$WORK/out/pzg23_zniffer.hex"
sha256sum "$WORK/out/pzg23_zniffer.gbl" "$WORK/out/pzg23_zniffer.hex"
