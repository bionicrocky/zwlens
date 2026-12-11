# Plan: Zigbee and Thread (IEEE 802.15.4) in SeeWave

Status: draft, not started. Written 2026-11-24.

## Goal

Do for Zigbee, and later Thread, what SeeWave does for Z-Wave:

- capture the radio traffic with a spare USB stick;
- turn it into conversations, a node list and a network map;
- give a health score, plain-English findings and fixes in the order to try them.

The first stick is the SONOFF Dongle Plus MG24 (EFR32MG24, on `/dev/ttyUSB0`). On 2026-11-23 it answered an ASH
reset with an EmberZNet reply, so it runs Silicon Labs' Zigbee NCP firmware.

## What "anything 802.15.4" means in practice

The stick's radio hears every IEEE 802.15.4 frame on **one 2.4 GHz channel at a time**. There are 16 channels, 11 to 26.

| Protocol on 802.15.4 | Captured? | Decoded, and with what |
|---|---|---|
| **Zigbee** (Zigbee 3.0, ZHA, Hue, IKEA, Aqara…) | Yes | MAC and NWK headers without a key. Commands (ZCL) need the **network key**. |
| **Thread** (including Matter over Thread) | Yes | MAC header without a key. IPv6, MLE and routing need the **Thread network key**. |
| **Matter** application messages | Captured, not readable | Encrypted with per-session keys that a sniffer can't get. We can still show who talks to whom (UDP 5540), how often, and whether it arrived. |
| Zigbee RF4CE remotes, WirelessHART, ISA100, raw 6LoWPAN | Yes | MAC layer only; out of scope beyond "unknown 802.15.4 traffic". |
| Sub-GHz 802.15.4g (Wi-SUN, some smart meters) | **No** | The MG24 has no sub-GHz radio. |
| Bluetooth, Wi-Fi, Z-Wave | **No** | Different radios. |

Zigbee and Thread usually run on different channels, so watching both means hopping channels. Hopping misses traffic on
the channels it isn't listening to.

## How capture works

- Stock EmberZNet NCP firmware includes the **manufacturing library (mfglib)**. `mfglibStart(rxCallback=true)` makes the
  radio report every frame with a valid CRC through `mfglibRxHandler`, with link quality (LQI) and RSSI.
- Existing tools that use this:
  - `ember-zli sniff` (needs firmware 7.4.x or later);
  - zigpy-cli `packet-capture` and the older bellows dump.
- Frames that fail the CRC are not reported, and MAC ACKs may be missing on some firmware versions, so "no ACK seen"
  must be treated with care. The Zniffer has the same limitation today.
- Sniffing takes over the whole stick. It must be a **spare** stick, never the one running the user's Zigbee network.

## Phases

### Phase 0: feasibility test (small)

- Add a standard-library ASH and EZSP client:
  - ASH framing, CRC, byte stuffing, data randomisation, ACK numbers;
  - EZSP version negotiation;
  - `getValue(VERSION_INFO)`;
  - `mfglibStart`, `mfglibSetChannel` and `mfglibRxHandler`.
- Capture 10 minutes on the home Zigbee channel. Write a `.pcap` with link type 195 (802.15.4 with FCS) and open it in
  Wireshark to check the frames.
- **Decision point:** does the MG24 firmware support mfglib? If not, the fallbacks are:
  - flash a sniffer firmware (needs the user's OK);
  - use a different stick, such as an nRF52840 dongle with nRF Sniffer;
  - import pcaps only.

### Phase 1: import captures and decode the frames

- Parse pcap and pcapng with link types 195, 230 and 283 (TAP), plus ZEP over UDP. This means captures from Wireshark,
  ember-zli, zigpy-cli and nRF Sniffer all load, whatever stick made them.
- Write an 802.15.4 MAC decoder: frame type, PAN ID, short and extended addresses, sequence number, ACK request,
  security header.
- Write a Zigbee NWK and APS header decoder for the unencrypted parts: NWK source and destination, radius, sequence,
  and command frames such as Link Status, Route Request/Reply, Route Record, Leave, Rejoin and Network Status (route
  errors).
- Teach the model about the new data:
  - `Frame` gains `tech` (`zwave`, `zigbee`, `thread`), `lqi`, and extended addresses;
  - `home` becomes the PAN ID, `src` and `dst` the NWK addresses, and `txn` the MAC sender, as for routed Z-Wave.

### Phase 2: live capture from the Sonoff stick

- Add a Sources panel entry like the Zniffer one. It reuses the port detection and the "who holds this port" check,
  and never sends to a busy port.
- Add a channel picker, plus a "find my network" scan that hops channels and lists PAN IDs heard on each.
- Show the Wi-Fi overlap: Zigbee 11–14 sit on Wi-Fi channel 1, and so on.

### Phase 3: decryption with the network key

- Add pure-Python AES-128 and CCM*, because the standard library has no AES. That is about 150 lines, and fast enough
  for home traffic volumes.
- The user pastes the key. Show where to find it: Zigbee2MQTT `configuration.yaml` (`network_key`), a ZHA network backup,
  and the Hubitat or SmartThings key where they expose it.
- Store the key locally with 0600 permissions. Never put it in exports or reports, and offer "forget key".
- Learn the short-to-extended address map from traffic. The decryption nonce needs it.
- Also check for the well-known default Trust Center link key (`ZigBeeAlliance09`). Joins secured with it reveal the
  network key, which is a real security finding.
- Decode ZCL: on/off, level, attribute reports, IAS zone, OTA, door locks, thermostats.

### Phase 4: Zigbee analysis, findings and guides

- Build a separate `analysis_zigbee.py` that returns the same structure as the Z-Wave analysis (network, nodes,
  issues, suggestions, conversations), so the UI is reused.
- Add the network map from Link Status costs and LQI between neighbours, which is better data than Z-Wave gives.
- First set of findings:
  - weak links (LQI or RSSI);
  - route errors and frequent route discovery;
  - devices rejoining or leaving;
  - APS retries and no-ACK;
  - end devices that lost their parent;
  - too few routers, and battery-only areas;
  - a Wi-Fi channel clash;
  - PAN ID conflicts with neighbours;
  - insecure joins;
  - OTA in progress (slows the network).
- Add a knowledge base and guides for:
  - coordinators: Zigbee2MQTT, ZHA, Hue Bridge, Hubitat, SmartThings, IKEA Dirigera;
  - common devices: Aqara/Xiaomi (strict parent quirks), IKEA, Hue, Sonoff, Tuya.

### Phase 5: Thread and Matter over Thread

- Decode 6LoWPAN, IPv6, UDP and MLE.
- Derive Thread keys from the network key (HMAC-SHA256, which is in the standard library).
- Show leader, routers, children and border routers.
- Findings:
  - partitions and multiple leaders;
  - too few routers;
  - sleepy devices polling too slowly or too often;
  - border router changes.
- Matter: identify Matter traffic and its endpoints. The commands stay encrypted.
- Show where to find the Thread dataset: Home Assistant Thread integration, OTBR `ot-ctl dataset active -x`.

## Design decisions to make

1. **One app or a mode switch:** one SeeWave with a technology selector per capture (recommended), or separate tabs per
   technology.
2. **Order:** Zigbee first (recommended, since the stick already runs Zigbee firmware), or Thread first if Matter
   devices are the bigger concern.
3. **Firmware:** keep the stock firmware and use mfglib (recommended), or allow flashing a dedicated sniffer firmware.

## The user's setup (answered 2026-11-24)

- Zigbee is run by Amazon Echo devices with built-in Zigbee and a SmartThings hub. These are most likely **two separate
  Zigbee networks**, each with its own PAN ID and possibly its own channel. The "find my network" scan must list every
  PAN it hears, and the analysis must keep them apart (like the "other home IDs" handling for Z-Wave).
- Both the Echo and the SmartThings hub are Thread border routers. Thread is in scope for phase 5.
- Neither Amazon nor SmartThings shows the Zigbee or Thread network key to users. SmartThings Advanced
  (my.smartthings.com/advanced) shows the Zigbee channel and PAN ID, but not the key.

## Getting the Zigbee key without the controller's help

- When a device joins, the coordinator sends it the network key, encrypted with that device's link key.
- Many Zigbee devices join with the well-known default link key (`ZigBeeAlliance09`). If SeeWave is capturing on the
  right channel while such a device is added or re-paired, it can decrypt that message and learn the network key.
- Devices that join with an install code (printed QR code) use a unique link key, so this does not work for them. Pair
  an older or simpler device instead.
- The key stays valid until the coordinator rotates it. If decryption stops working, capture another join.
- **Phase 3 therefore adds "Learn key from a join":**
  - prompt the user to put the Echo or SmartThings into pairing mode and add or re-pair one device;
  - detect the Transport Key command, extract and store the key, and confirm it decrypts later traffic.
- This is also the security finding listed in phase 4: anyone nearby who captures a join can do the same.
- Thread keys can't be learned this way. Thread commissioning is DTLS-protected. Without the key, Thread analysis is
  limited to the MAC layer (who talks to whom, signal, retries).

## Risks

- mfglib may be disabled in some firmware builds. Phase 0 finds out first.
- One channel at a time: hopping drops traffic, so analysis must know its coverage per channel.
- The Sonoff stick sits on the same 2.4 GHz band as Wi-Fi. Its RSSI is a single observer's view, as with the Zniffer.
- Network keys are sensitive. Keep them out of logs, exports, screenshots and commits.
