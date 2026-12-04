# Contributing

Run commands from the repository root. Home Assistant does not run natively on Windows;
use Linux or WSL.

## Development

Device models and payload decoding live in the
[`dragino-lorawan`](https://github.com/tomfrenzel/dragino-lorawan) library, which
uses the shared LoRaWAN dependency provided by Home Assistant. Payload and command
changes belong there; this repository maps devices to Home Assistant entities.

```sh
uv sync --group dev
uv run python script/prepare_tests.py
uv run python script/sync_catalog_translations.py --check
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

The development environment pins Core and its test helpers to the same revision.
Runtime requirements in the integration manifest must match the development
dependency pins in `pyproject.toml`. CI checks both dependency and release versions
with `python3 script/check_release_versions.py`.

The all-device entity baseline is integration commit `8d2b823` and library
commit `93e14f90c6282fb66613f217b1ebdb831279c88f`. This branch deliberately
uses a full Git revision requirement for the unreleased library in both
dependency manifests and the lock. Do not substitute the published package
with the same version: its API differs.

Device-local catalogs live in `custom_components/dragino_lorawan/models`.
They use typed getters and library commands, not payload decoding or opcode
encoding. Document every unmapped application command in the device inventory.
Control readback never restores from local requested values. Generate missing
English fallback names with `uv run python script/sync_catalog_translations.py`;
existing translations are preserved.

## Tests

Tests use Home Assistant's official pytest helpers and an in-memory connection.
They cover discovery, decoded readings, entity identity, connection loss,
reconnection, and removal, plus output commands and errors.
Catalog and shared-control tests also cover firmware/mode applicability,
configuration readback, exact library downlinks, unknown/write-only state,
validation, transport failure, cancellation and enqueue deadlines.
Payload tests use codec examples, including the ChirpStack LDS02 and LWL02 fixtures.
Decoder-only tests live in the `dragino-lorawan` library.
LT-22222-L commands were also exercised against a simulated ChirpStack radio during the
original PoC.

## Home Assistant compatibility

The **CI** workflow runs on pushes, pull requests, weekly, and manually. It tests:

- **Pinned:** the Core revision pinned in `pyproject.toml` and `uv.lock`.
- **Dev:** the current Home Assistant `dev` branch.

It also validates the integration with hassfest.

## Releases

Use Conventional Commit PR titles and squash merges (`fix:`, `feat:`, or `feat!:`).
Release Please maintains the version files and release notes in a reviewed release
PR. Do not bump versions manually.

## References

Payload references: [Dragino TTN codecs](https://github.com/TheThingsNetwork/lorawan-devices/tree/master/vendor/dragino).

LDS02 and LWL02 profiles were identified from
[LoRaWANDeviceProfiles](https://github.com/BenAhrdt/LoRaWANDeviceProfiles/tree/main/DeviceProfiles/Dragino)
and checked against the
[ChirpStack catalog](https://github.com/chirpstack/chirpstack-device-profiles/tree/master/vendors/dragino).
