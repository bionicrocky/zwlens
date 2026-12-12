# SeeWave for Home Assistant

Controls a SeeWave server (the add-on in `addon/seewave`, or any SeeWave reachable on the network).

Entities:
- `switch.seewave_capture`: start or stop the live capture.
- `select.seewave_source`: follow the Z-Wave JS server, or capture raw RF from the Zniffer stick.
  Changing it while capturing restarts the capture on the new source.
- Sensors: capture state, frames in the live capture, nodes seen, messages per minute, last error.

Install: copy `custom_components/seewave` to `/config/custom_components/`, restart, then
Settings > Devices & services > Add integration > SeeWave. Defaults suit the local add-on
(host `local-seewave`, port 8377). If SeeWave runs with `SEEWAVE_TOKEN`, enter it as the token.
