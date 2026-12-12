# SeeWave in Home Assistant

Two pieces, both in this repo:

- `addon/seewave`: a local Home Assistant add-on ("app" in current HA) that runs SeeWave and
  shows it in the sidebar through ingress. No port is published on the host.
- `integrations/ha_seewave`: a custom integration (HACS layout) that controls it.

## Install

1. Assemble the add-on: `tools/ha-addon-sync.sh` (writes `build/ha-addon/seewave`, the add-on
   files plus the `seewave` package).
2. Copy that folder to Home Assistant's local add-on folder: `/local_apps/seewave`
   (called `/addons/seewave` on older HA versions), e.g. over the Terminal & SSH add-on.
3. Settings > Add-ons > Add-on store > ⋮ > Check for updates, then install and start **SeeWave**.
   Turn on "Show in sidebar".
4. Copy `integrations/ha_seewave/custom_components/seewave` to `/config/custom_components/`,
   restart Home Assistant, then Settings > Devices & services > Add integration > **SeeWave**.
   The defaults (host `local-seewave`, port 8377) fit the add-on.

To update: bump `version` in `addon/seewave/config.yaml`, repeat steps 1–2, then update the
add-on from the store; for the integration copy the folder again and restart Home Assistant.

## Add-on options

| Option | Default | Meaning |
|---|---|---|
| `source` | `zwave_js` | What to capture at start: `zwave_js`, `zniffer` or `none` |
| `zwave_js_url` | `ws://core-zwave-js:3000` | The Z-Wave JS add-on's server |
| `zniffer_device` | the PZG23's `/dev/serial/by-id/...` path | A stick running Zniffer firmware |
| `zniffer_region` | unset | Zniffer region id, if not the stick's default |

## Entities

| Entity | What it is |
|---|---|
| `switch.seewave_capture` | Start/stop the live capture |
| `select.seewave_source` | "Z-Wave JS (follow)" or "Zniffer stick (raw RF)"; changing it while capturing restarts the capture there |
| `sensor.seewave_capture_state` | connecting / subscribing / connected / reconnecting / error / idle; attributes: source URL, server messages, log events, age of the last message, info |
| `sensor.seewave_frames_captured` | Frames between devices (background-noise readings are not counted) |
| `sensor.seewave_background_noise_readings` | Background-noise readings (diagnostic) |
| `sensor.seewave_noise_floor` | Median background noise, dBm |
| `sensor.seewave_nodes_seen` | Nodes seen in the capture |
| `sensor.seewave_messages_per_minute` | Message rate |
| `sensor.seewave_last_error` | Last capture error, or "none" |

The integration polls `/api/analysis` every 10 s and refreshes right after a switch or select change.

## Follow Z-Wave JS vs. Zniffer

- **Follow Z-Wave JS** reads the Z-Wave JS driver log stream. It only sees traffic that this
  controller sends or receives, so it shows nothing until devices are included in that network.
  The driver writes serial frames to its log only at `debug`, so while following, SeeWave raises
  the Z-Wave JS log level to `debug` and puts the old level back when the capture stops or the
  add-on stops. Expect a much chattier Z-Wave JS add-on log while SeeWave follows.
  "Connected" means the subscription succeeded; SeeWave pings after 15 s of silence, reports an
  error after 45 s without a reply and reconnects every 10 s.
- **Zniffer** captures raw RF from every Z-Wave network in range, but needs a stick running
  Zniffer firmware. A controller stick answers nothing and the capture reports an error.

## Security

The add-on's API has no token by default; it is only reachable on Home Assistant's internal
network and through ingress. SeeWave supports `SEEWAVE_TOKEN` (bearer token or cookie), but
setting it in the add-on would currently also lock out the ingress panel.

## Related tooling

- `tools/unraid-usb-pin/`: keeps the radio sticks passed through to the HA VM on Unraid.
- `tools/zwa2flash/`: ZWA-2 flashing; `xmodem_gbl.py` uploads a `.gbl` straight through the Gecko
  bootloader menu (115200 baud, XMODEM-CRC) when zwave-js cannot see the bootloader.

## Rollback

Remove the SeeWave integration entry and `/config/custom_components/seewave`, uninstall the add-on,
and restart Home Assistant. Nothing else in Home Assistant is changed permanently (the Z-Wave JS log
level returns to its configured value when the add-on restarts).
