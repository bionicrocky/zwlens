# SeeWave

Opens SeeWave in the Home Assistant sidebar (ingress). No port is published on the host; the
SeeWave custom integration reaches it on the internal network at `local-seewave:8377`.

Options:
- `source`: what to capture at start-up. `zwave_js` follows the Z-Wave JS add-on's server
  (`zwave_js_url`, default `ws://core-zwave-js:3000`); `zniffer` captures raw RF from
  `zniffer_device` (needs a stick running Zniffer firmware); `none` starts idle.
- The capture can be started, stopped and switched at any time from the SeeWave integration
  (switch and select entities) or from the Sources tab in the UI.
