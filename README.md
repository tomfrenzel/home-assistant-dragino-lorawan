[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=tomfrenzel&repository=home-assistant-dragino-lorawan&category=integration)

# Dragino LoRaWAN

Use Dragino devices with Home Assistant's LoRaWAN connections.
Requires Home Assistant 2026.11.0b0 or newer, including 2026.11 beta releases.

## Maintenance

This integration started as Balloob's (@balloob) proof of concept. With his
agreement, maintenance has moved to
[tomfrenzel/home-assistant-dragino-lorawan](https://github.com/tomfrenzel/home-assistant-dragino-lorawan).
All new development will happen in this repository, not the original
balloobbot repository. Please submit issues and pull requests here.

## Install

1. Open the HACS link above and download the integration.
2. Restart Home Assistant.
3. Configure a connection supported by your device in the table below.
4. Add your device to the network server using its official catalog profile.
5. Open **Settings > Devices & services** and configure the discovered
   **Dragino** integration. You can also select it under **Add integration**.

To install manually, copy `custom_components/dragino_lorawan` into your Home
Assistant `config/custom_components` directory and restart.

### Unreleased library support on this branch

This development branch pins `dragino-lorawan` to commit
`93e14f90c6282fb66613f217b1ebdb831279c88f`, not the published 0.2.0 package.
Home Assistant installs that exact Git revision; Git and access to GitHub are
required. No library or integration release is implied.

All nine supported models now expose additional typed measurements, diagnostics,
capability flags, requests and safely representable configuration controls.
Existing entity IDs remain stable. Per-device API inventories list the mappings,
units, firmware/mode guards and commands requiring atomic multi-parameter UI
or missing library support:

| Model | Entity and command inventory |
| --- | --- |
| CPL03-LB | [CPL03-LB](docs/devices/cpl03lb.md) |
| LDS02 | [LDS02](docs/devices/lds02.md) |
| LWL02 | [LWL02](docs/devices/lwl02.md) |
| LDDS75 | [LDDS75](docs/devices/ldds75.md) |
| LHT52 | [LHT52](docs/devices/lht52.md) |
| LHT65 | [LHT65](docs/devices/lht65.md) |
| LHT65N | [LHT65N](docs/devices/lht65n.md) |
| LSE01 | [LSE01](docs/devices/lse01.md) |
| LT-22222-L | [LT-22222-L](docs/devices/lt22222l.md) |

Configuration numbers, switches and selects show **device-reported state only**.
Write-only settings remain unknown. Their `last_requested` attribute persists
local intent across reloads/restarts and is explicitly unverified:
`request_is_confirmation=false`. `readback` identifies reported versus write-only
controls; it does not confirm any request. Requests are recorded only after
successful queue submission. A queue response, transmission or ACK cannot confirm
application, and a failed/cancelled request does not change readings or local
intent. Queue waits are bounded to 30 seconds; timeout does not remove a command
already submitted to the network server.

Mode/firmware-dependent controls are unavailable until the library can establish
their applicability. No mode changes, count resets, power changes or status
requests run automatically. Diagnostic entities are generally disabled by
default. New names use English fallback translations where a localized name is
not yet available. No live hardware was changed or tested for this branch.

## Devices

| Model | Entities | Connections |
| --- | --- | --- |
| LT-22222-L | Two relays, two digital outputs, two digital inputs, voltage, current, counters, and firmware | ChirpStack and The Things Network / The Things Stack |
| LDS02 | Door state, open alarm, event count, last opening duration, battery percentage, and battery voltage | ChirpStack and The Things Network / The Things Stack |
| LWL02 | Water leak, event count, last leak duration, battery percentage, battery voltage, reporting interval, and Request reset | ChirpStack and The Things Network / The Things Stack |
| LHT65 | Temperature, humidity, battery percentage, battery voltage, and external probe readings | The Things Network / The Things Stack |
| CPL03-LB | Single contact and alarm, three pulse counters or three contact inputs, last event duration, battery percentage, battery voltage, firmware, work mode, and Request device status | ChirpStack and The Things Network / The Things Stack |
| LHT65N | Temperature, humidity, battery percentage, battery voltage, external probe readings (including SHT31 humidity), firmware, and Request device status | ChirpStack |
| LDDS75 | Distance, battery percentage, battery voltage, external probe temperature, ultrasonic probe connectivity, and interrupt event | ChirpStack and The Things Network / The Things Stack |
| LHT52 | Temperature, humidity, battery percentage, battery voltage, external probe temperature and connectivity, and firmware | The Things Network / The Things Stack |
| LSE01 | Soil moisture, soil temperature, soil conductivity, battery percentage, battery voltage, external probe temperature, and interrupt event | The Things Network / The Things Stack |

LT-22222-L input measurements depend on its reporting mode. Its firmware version
remains unknown until a port-5 device-status report arrives. Use its explicit
**Request device status** button to request this report.

LHT65 and LHT65N illuminance, external voltage, and external counter entities,
and LHT65N external humidity (SHT31 probe), are disabled by
default; enable the ones that match your attached probe. LHT65N poll replies
and retransmitted readings do not replace live readings. Its **Request device
status** button queues `26 01` on port 2; the port-5 reply supplies the firmware
version and battery voltage. The LHT65N is only in the ChirpStack device catalog.

LDDS75 distance is reported in millimetres and stays unknown when the ultrasonic
probe is not connected or the reading is out of range (20 mm or less). The
optional DS18B20 probe temperature is disabled by default. **Ultrasonic probe**
(firmware v1.1.4 and later) shows whether the distance
probe is connected.

LDDS75 **Interrupt** events fire when a reading was sent because the
external interrupt pin triggered (see `AT+INTMOD`), for example from a button or
reed switch. Scheduled readings and retransmitted older readings do not fire it.

LHT52 external probe temperature is disabled by default; **External probe**
connectivity is enabled. Its readings do not
include the battery voltage; the firmware version and battery voltage come from
the port-5 status report the sensor sends after joining and every 12 hours.

LSE01 **Interrupt** events fire when a reading was sent because the
external interrupt pin triggered (see `AT+INTMOD`), for example from a button or
reed switch. Scheduled readings and retransmitted older readings do not fire it.

LSE01 soil conductivity is reported in µS/cm. In `AT+MOD=1` (raw dielectric
mode) the soil readings stay unknown. The optional DS18B20 probe temperature is
disabled by default.

Relay and digital-output commands wait up to 30 seconds for acknowledgement.
Their state changes when the device reports it. A timeout does not remove a
queued command from the network server.

For LWL02, **Reporting interval** sets the periodic keep-alive interval in seconds.
It remains unknown because the sensor does not report that setting; the
persisted `last_requested` attribute shows unverified local intent.
Leak-triggered reports are not implicitly changed.
**Request reset** clears both the event count and last leak duration on the sensor.
The displayed readings change when the sensor reports them.

For CPL03-LB, single-contact mode reports its contact, alarm, pulse count, and last
event duration in **seconds** (open or closed, depending on the trigger setting).
Three-counter mode (`AT+MOD=2`, port 6) reports PA8, PA4, and PB15 pulse counts;
three-interrupt mode (`AT+MOD=3`, port 7) reports their contact levels and separate
trigger flags instead. People-counter mode (port 8) reports two directional
counts, not reliable occupancy.
Entities for all four modes are registered with stable IDs; changing modes
clears readings that the new mode does not report.
Pulse counts use cumulative statistics only in `CMOD=SUM`; interval counts
(`CMOD=PART`) are not treated as growing totals. History and configuration
responses do not replace live readings. The pinned library does not provide a
reviewed history API, so no history entities or history polling are invented.
The explicit **Request configuration** button requests the documented port-4
readback subset; other settings remain write-only.

**Request device status** queues `26 01` on port 2. A later port-5 reply supplies
the firmware version and battery voltage; it does not supply a battery percentage.
See the [CPL03-LB manual](https://docs.dragino.com/docs/LoRaWAN-End-Node/door-water-leak-contact-sensors/cpl03-lb/).

These controls queue a downlink and return without waiting for device acknowledgement.
The sensor receives it after a subsequent uplink. The connection's API key needs
downlink write permission. See [Dragino's downlink commands](https://wiki.dragino.com/docs/LoRaWAN-End-Node/door-water-leak-contact-sensors/lwl02/#44-downlink-payload).

Devices are matched by catalog identity. Renaming a custom profile to a supported
model does not make it discoverable. One integration entry handles matching
devices across all configured LoRaWAN connections.

Among diagnostic entities, only battery percentage, battery voltage, work mode,
firmware version, external probe connection status, and buttons are enabled by
default. All other diagnostics (for example event count, event duration, flags,
and capabilities) are disabled by default; enable them in the entity settings if
needed. LDS02 and LWL02 cannot change their work mode, so their work mode and
their combined-mode-only sensor (LDS02 moisture, LWL02 door) are disabled by
default too. Existing entity registry entries keep their enabled or disabled state.

Every model also has disabled-by-default diagnostic **Signal strength** (RSSI)
and **Signal-to-noise ratio** (SNR) entities. They show the strongest gateway
reception of the latest uplink, for any payload port, when the LoRaWAN
connection reports gateway metadata.

Battery percentage uses LoRaWAN device-status reports when available. LDS02 and
LWL02 otherwise estimate it from uplink voltage, following the
[device profile decoders](https://github.com/BenAhrdt/LoRaWANDeviceProfiles/tree/main/DeviceProfiles/Dragino):
2.1 V is 0% and 3.1 V is 100%, with values clamped to that range. LHT65,
LHT65N, LHT52, CPL03-LB, LDDS75, and LSE01 battery percentage remains unknown
until a LoRaWAN device-status report supplies it.

Readings remain unknown until an uplink or status report supplies them.

Brand images are included in the integration's `brand` directory.

## Development

See [CONTRIBUTING.md](.github/CONTRIBUTING.md) for the development setup, tests, and payload references.
