DOMAIN = "seewave"
CONF_TOKEN = "token"
CONF_ZWAVE_JS_URL = "zwave_js_url"
CONF_ZNIFFER_DEVICE = "zniffer_device"
DEFAULT_HOST = "local-seewave"
DEFAULT_PORT = 8377
DEFAULT_ZWAVE_JS_URL = "ws://core-zwave-js:3000"
DEFAULT_ZNIFFER_DEVICE = (
    "/dev/serial/by-id/usb-SONOFF_SONOFF_ZWave_Dongle-PZG23_7896cba2688cf01197ac26b9d9065118-if00-port0"
)
SOURCE_ZWAVE_JS = "Z-Wave JS (follow)"
SOURCE_ZNIFFER = "Zniffer stick (raw RF)"
SOURCES = [SOURCE_ZWAVE_JS, SOURCE_ZNIFFER]
SCAN_SECONDS = 10
