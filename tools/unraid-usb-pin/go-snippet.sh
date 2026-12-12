# >>> HA USB pin (added 2026-12-12) >>>
# Keeps ZWA-2, MG24 and PZG23 passed through to the HomeAssistant VM by USB serial number.
# See /boot/config/usb-pin/ha-usb-pin.sh; log /var/log/ha-usb-pin.log
cp /boot/config/usb-pin/99-ha-usb-pin.rules /etc/udev/rules.d/ && udevadm control --reload-rules
( crontab -l 2>/dev/null | grep -v "ha-usb-pin"
  echo "*/2 * * * * sh /boot/config/usb-pin/ha-usb-pin.sh"
) | crontab -
# <<< HA USB pin <<<
