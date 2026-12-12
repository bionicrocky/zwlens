#!/bin/sh
# Keep Rocky's radio sticks passed through to the HomeAssistant VM, matched by USB serial number.
# Why: the MG24 (Zigbee) and PZG23 (Z-Wave) both report 10c4:ea60, so libvirt must pin them by
# bus/device number, and those numbers change on replug, reflash or host reboot.
# What it does (idempotent, safe to run any time):
#   - live (VM running): attach each stick at its current address, detach stale entries for the same vendor:product
#   - persistent config: rewrite the 10c4:ea60 address pins to the sticks' current addresses
#     (the ZWA-2 is unique by vendor:product, so its config entry is left alone)
# Run by: cron every 2 min and udev on plug-in (both installed from /boot/config/go). Log: /var/log/ha-usb-pin.log
VM=HomeAssistant
SERIALS="1CDBD4AD2420 96e3936474f5ef11beb1a0a29ed47d52 7896cba2688cf01197ac26b9d9065118"   # ZWA-2, MG24, PZG23
PINNED_VIDPID="10c4:ea60"
LOG=/var/log/ha-usb-pin.log

exec 9>/var/run/ha-usb-pin.lock
flock -n 9 || exit 0
virsh domstate "$VM" >/dev/null 2>&1 || exit 0
log() { echo "$(date '+%F %T') $*" >> "$LOG"; logger -t ha-usb-pin "$*"; }

xml_for() {  # vid pid bus dev
  printf '<hostdev mode="subsystem" type="usb" managed="no"><source startupPolicy="optional"><vendor id="0x%s"/><product id="0x%s"/><address bus="%s" device="%s"/></source></hostdev>' "$1" "$2" "$3" "$4"
}

# desired "vid pid bus dev" lines, from sysfs
desired=""
for s in $SERIALS; do
  for d in /sys/bus/usb/devices/*; do
    [ -f "$d/serial" ] && [ "$(cat "$d/serial")" = "$s" ] || continue
    desired="$desired$(cat "$d/idVendor") $(cat "$d/idProduct") $(cat "$d/busnum") $(cat "$d/devnum")
"
  done
done

existing() {  # $1 = virsh dumpxml flags; prints "vid pid bus dev" for usb hostdevs that have an address
  virsh dumpxml $1 "$VM" | awk '
    /<hostdev .*type=.usb./ {h=1; v=p=b=dv=""}
    h && /<vendor /  {match($0,/0x[0-9a-fA-F]+/); v=substr($0,RSTART+2,RLENGTH-2)}
    h && /<product / {match($0,/0x[0-9a-fA-F]+/); p=substr($0,RSTART+2,RLENGTH-2)}
    h && /<source/ {s=1} h && /<\/source>/ {s=0}
    h && s && /<address / {match($0,/bus=.[0-9]+/); b=substr($0,RSTART+5,RLENGTH-5); match($0,/device=.[0-9]+/); dv=substr($0,RSTART+8,RLENGTH-8)}
    h && /<\/hostdev>/ {h=0; if (b!="") print v, p, b, dv}'
}

sync_scope() {  # $1 = live|config, $2 = vid:pid filter regex
  flags=""; [ "$1" = config ] && flags="--inactive"
  want=$(printf '%s' "$desired" | grep -E "^($2) " )
  have=$(existing "$flags" | grep -E "^($2) ")
  tmp=$(mktemp)
  printf '%s\n' "$have" | while read -r v p b dv; do
    [ -n "$v" ] || continue
    printf '%s\n' "$want" | grep -qx "$v $p $b $dv" && continue
    xml_for "$v" "$p" "$b" "$dv" > "$tmp"
    virsh detach-device "$VM" "$tmp" --"$1" >/dev/null 2>&1 && log "$1: detached stale $v:$p at $b/$dv"
  done
  printf '%s\n' "$want" | while read -r v p b dv; do
    [ -n "$v" ] || continue
    printf '%s\n' "$have" | grep -qx "$v $p $b $dv" && continue
    xml_for "$v" "$p" "$b" "$dv" > "$tmp"
    if virsh attach-device "$VM" "$tmp" --"$1" >/dev/null 2>&1; then log "$1: attached $v:$p at $b/$dv"
    else log "$1: FAILED to attach $v:$p at $b/$dv"; fi
  done
  rm -f "$tmp"
}

all=$(printf '%s' "$desired" | awk '{print $1":"$2}' | sort -u | sed 's/:/ /' | paste -sd'|' -)
[ -n "$all" ] || exit 0
[ "$(virsh domstate "$VM")" = running ] && sync_scope live "$all"
sync_scope config "$(echo "$PINNED_VIDPID" | sed 's/:/ /')"
