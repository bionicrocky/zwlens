# Unraid USB pinning for the Home Assistant VM

The MG24 (Zigbee) and PZG23 (Z-Wave) sticks both report USB ID 10c4:ea60, so libvirt can only tell
them apart by bus/device number, and those numbers change on replug, reflash or host reboot.
`ha-usb-pin.sh` finds each stick by USB serial number and keeps the HomeAssistant VM's
passthrough correct, live and in the saved VM config. It is idempotent and only logs changes.

Install on the Unraid host (192.168.1.151):

1. Copy `ha-usb-pin.sh` and `99-ha-usb-pin.rules` to `/boot/config/usb-pin/`.
2. Append `go-snippet.sh` to `/boot/config/go` (keep a backup of `go` first).
   It installs the udev rule (runs the script when a stick appears) and a cron job every 2 minutes.
3. Run the snippet's commands once by hand to apply without rebooting.

Edit `VM` and `SERIALS` at the top of the script for other sticks. Log: `/var/log/ha-usb-pin.log`.

Rollback: restore `/boot/config/go` from the backup, remove the `ha-usb-pin` crontab line and
`/etc/udev/rules.d/99-ha-usb-pin.rules`, then `udevadm control --reload-rules`.
