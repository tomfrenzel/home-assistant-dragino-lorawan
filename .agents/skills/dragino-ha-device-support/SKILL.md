---
name: dragino-ha-device-support
description: Add a new Dragino LoRaWAN model to the dragino_lorawan Home Assistant integration once a published dragino-lorawan release supports it. Covers the typed entity and action catalog, translations, service definitions, catalog tests, the device guide and the README row. Uses LDDS75, LSE01 and CPL03-LB as references. Payload decoding and downlink encoding belong to the dragino-lorawan library and its dragino-device-support skill. Every catalog is standalone, so parallel agents can open separately mergeable PRs.
---

# Add a Dragino device to the Home Assistant integration

Map a model from the `dragino-lorawan` library to Home Assistant entities
and actions, end to end. This repository never decodes payloads, encodes
downlinks, tracks pending mode changes or compares firmware for commands. The
library does all of that; a catalog only says which typed getter or command
becomes which entity.

Handle one new device per invocation. Start other agents only when the user
asks for delegation.

## 0. Prerequisite: library support

1. Read the library pin in
   [manifest.json](../../../custom_components/dragino_lorawan/manifest.json)
   (`requirements`), for example `dragino-lorawan==0.3.0`.
2. Inspect the model in that exact release, not in a local editable checkout.
   In the dev environment (see [Validation](#8-tests-and-validation)) run:

   ```python
   import importlib.metadata, inspect
   import dragino_lorawan
   from dragino_lorawan import <Class> as Model

   print(dragino_lorawan.__file__, importlib.metadata.version("dragino-lorawan"))
   print(Model.model_name, Model.identifiers)
   for name, member in vars(Model).items():
       if name.startswith("_"):
           continue
       if isinstance(member, property):
           print("property", name, "->", inspect.signature(member.fget).return_annotation)
       elif inspect.iscoroutinefunction(member):
           print("command ", name, inspect.signature(member))
   ```

   The path must point into `site-packages`, and the version must equal the pin.
   Also read the library's protocol guide at the matching tag:
   `https://github.com/tomfrenzel/dragino-lorawan/blob/<version>/docs/devices/<guide>.md`.
3. Stop and do the library work first, using the library's
   `dragino-device-support` skill, if any of these is true:
   - the model is missing;
   - a needed getter, command or `supports_*` capability is missing;
   - a decode or command is wrong.

   Never work around the library here.
4. If the model exists only in a newer published release, the pin has to be
   bumped. Do this in a separate prerequisite PR (`fix: bump dragino-lorawan to
   <version>`), because the bump affects every device:
   - update `requirements` in the manifest;
   - update the `dev` pin in
     [pyproject.toml](../../../pyproject.toml);
   - run `uv lock`;
   - run `script/check_release_versions.py`;
   - run the full test suite.

   Only published PyPI releases are allowed.

## 1. Identify names

Derive every name from the library class:

| Item | Rule | Example |
| --- | --- | --- |
| Package `<pkg>` | Library package name, i.e. the class name in lower case | `CPL03LB` → `cpl03lb` |
| Catalog | `custom_components/dragino_lorawan/models/<pkg>.py` | `models/cpl03lb.py` |
| Catalog test | `tests/test_catalog_<pkg>.py` | `tests/test_catalog_cpl03lb.py` |
| Sensor fixture | `tests/fixtures/<pkg>.json` | `tests/fixtures/cpl03lb.json` |
| Device guide | `docs/devices/<pkg>.md`, with no hyphens (unlike library guides) | `docs/devices/cpl03lb.md` |
| Display name | The vendor's product name, normally `Model.model_name` | `CPL03-LB`, `LT-22222-L` |
| Action names | `<pkg>_<verb>_<object>` | `cpl03lb_set_mod2_trigger` |
| Branch | `feat/add-<pkg>` | `feat/add-cpl03lb` |
| PR title | `feat: add <MODEL> <short description>` | `feat: add LSE01 soil moisture and EC sensor` |

If the model or library class is ambiguous, ask before editing.

## 2. Standalone catalogs

- A catalog imports only:
  - its own library class;
  - Home Assistant constants;
  - `voluptuous` (for actions);
  - `..model_entities`.

  Never import another catalog. Duplicating a small lambda or helper is better
  than coupling two devices.
- Shared names, such as `reporting_interval` or `battery_voltage`, are
  translation conventions, not shared code.
- `model_entities.py`, `catalog.py`, `actions.py`, the coordinator, the
  platform modules and `conftest.py` are generic. If one device needs a change
  there, stop that part and describe a small prerequisite PR. Continue from
  `main` once it has merged.

## 3. Ownership

Each invocation owns these files:

| Path | Purpose |
| --- | --- |
| `custom_components/dragino_lorawan/models/<pkg>.py` | `DEVICE_TYPE` and `SPECS` |
| `tests/test_catalog_<pkg>.py` | All device-specific tests |
| `tests/fixtures/<pkg>.json` | Sensor replay fixture |
| `docs/devices/<pkg>.md` | User-facing device guide |

It may also add exactly one entry for its device to each of these shared files:

| Path | Entry |
| --- | --- |
| `custom_components/dragino_lorawan/models/__init__.py` | One name in the import and one in `CATALOGS`, both alphabetical |
| `custom_components/dragino_lorawan/strings.json` and `translations/en.json` | New entity keys, plus service entries for actions (identical in both files) |
| `custom_components/dragino_lorawan/translations/de.json` | The same keys, translated into German |
| `custom_components/dragino_lorawan/services.yaml` | One block per action |
| `custom_components/dragino_lorawan/sensor.py` | The class in the battery `isinstance` tuple, only for battery-powered devices |
| `tests/const.py` | One import and one `MODELS` entry |
| `tests/test_sensor.py` | One import and one `test_<pkg>_sensors` function |
| `tests/test_battery.py` | One fixture param and one payload entry, only for battery-powered devices with a TTS identity |
| `README.md` | One "Supported devices" row |

In `README.md`, change a shared sentence only if the new device makes it wrong.
One example is the Battery bullet, "all models except the LT-22222-L".

Treat everything else as read-only, especially:

- other catalogs;
- `model_entities.py`, `catalog.py`, `actions.py`, `coordinator.py`,
  `config_flow.py`, `__init__.py` and the platform modules other than the
  battery tuple;
- `manifest.json`, `pyproject.toml` and `uv.lock`; the only exception is the
  prerequisite pin bump from section 0;
- `script/`, CI, `tests/conftest.py`, other device tests and fixtures, and this
  skill;
- release versions (`.release-please-manifest.json`, the manifest `version`,
  `pyproject.toml` and `uv.lock`) and `release-please-config.json`.
  release-please owns these; never bump versions manually.

## 4. Parallel work and independent PRs

1. Inspect the status, branch, revision and existing support. Never overwrite
   unrelated changes or apply someone else's stash.
2. Start every agent from the same `main` revision, in its own worktree and
   branch. Respect an assigned branch, and never switch a shared worktree.
3. Each PR must pass on `main` plus its own changes, without any other device
   PR.
4. Shared files get one entry per device, in the established order, so that
   conflicts stay textual. Merge such PRs one at a time. Before each merge:
   - update the branch from `main`;
   - keep every device's entries, including in the translation JSON files;
   - check that the JSON is still valid;
   - rerun validation.

   Never resolve a conflict by dropping another device's entries.

## 5. Reference implementation

Read the current versions of:

- [LDDS75 catalog](../../../custom_components/dragino_lorawan/models/ldds75.py):
  a minimal catalog with readings, a capability, a write-only number and an
  event.
- [LSE01 catalog](../../../custom_components/dragino_lorawan/models/lse01.py):
  mode-dependent readings and a firmware-gated work-mode select.
- [CPL03-LB catalog](../../../custom_components/dragino_lorawan/models/cpl03lb.py):
  the full feature set, including actions, an enum work mode, counters and
  `cumulative`.
- [Spec types and entity behavior](../../../custom_components/dragino_lorawan/model_entities.py)
- [Catalog registration](../../../custom_components/dragino_lorawan/models/__init__.py)
- [Shared battery, RSSI and SNR sensors](../../../custom_components/dragino_lorawan/sensor.py)
- [Action registration](../../../custom_components/dragino_lorawan/actions.py)
  and [service definitions](../../../custom_components/dragino_lorawan/services.yaml)
- Tests: [LDDS75](../../../tests/test_catalog_ldds75.py),
  [LSE01](../../../tests/test_catalog_lse01.py) and
  [CPL03-LB](../../../tests/test_catalog_cpl03lb.py)
- Guides: [LDDS75](../../../docs/devices/ldds75.md) and
  [CPL03-LB](../../../docs/devices/cpl03lb.md)
- [CI workflow](../../../.github/workflows/ci.yml) and
  [contributing guide](../../../.github/CONTRIBUTING.md)

Read their current contracts instead of assuming them.

## 6. Inventory

Classify every public property and command from the section 0 output as one of:

- a reading;
- a diagnostic;
- a capability (`supports_*`);
- an occurrence timestamp (`*_at`);
- a setting that the device reports back;
- a write-only setting;
- a request or reset;
- an atomic multi-field command;
- not exposed, with a reason.

For each item, record the modes, the firmware gate and the valid range or
options, taking them from the library code and its guide. Everything not
exposed goes into the guide's final "not available" sentence.

Do not expose:

- keys or region changes;
- factory reset or OTA;
- raw downlinks or any other raw-command escape hatch.

## 7. Catalog rules

Catalog skeleton:

```python
"""<MODEL> <short description>."""

from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass
from homeassistant.const import EntityCategory, UnitOfElectricPotential

from dragino_lorawan import <Class>

from ..model_entities import SensorSpec, Spec

DEVICE_TYPE = <Class>
SPECS: tuple[Spec[<Class>], ...] = (
    SensorSpec(
        key="battery_voltage",
        translation_key="battery_voltage",
        name="Battery voltage",
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        suggested_display_precision=2,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value=lambda device: device.battery_voltage,
    ),
)
```

Then register it in `models/__init__.py`. Discovery comes from the library's
`identifiers`; the manifest's `lorawan` matchers are vendor-wide and need no
change.

### Choosing a spec

The specs are Home Assistant entity descriptions with extra fields. See
[model_entities.py](../../../custom_components/dragino_lorawan/model_entities.py).

| Library API | Spec |
| --- | --- |
| Numeric or string property | `SensorSpec(value=...)` |
| `bool \| None` property, including `supports_*` | `BinarySpec(value=...)` |
| `*_at` occurrence timestamp | `EventSpec(occurred_at=..., event_types=[...])` |
| `async_set_x(int)` | `NumberSpec(command=..., native_min_value=..., native_max_value=..., native_step=1)` |
| `async_set_x(bool)` | `SwitchSpec(command=...)` |
| A setter with a fixed set of values | `SelectSpec(options=(...), command=...)`, mapping each option to the library argument |
| No-argument request, clear or reset | `ButtonSpec(command=...)` |
| An output the device acknowledges and reports in telemetry | `OutputSpec(command=..., value=...)` |
| Arguments that must be sent together in one downlink | `ActionSpec(name=..., schema=..., command=...)` |

### State and validation

- There is no optimistic state:
  - Set `value=` on a command spec only if the device itself reports that
    setting through a library property.
  - Otherwise leave `value` out. The entity is then write-only and stays
    unknown; requests appear only in the `last_requested` attribute.
- Ranges, steps, units and options must match exactly what the library
  validates. The library stays the final validator. Let its `ValueError`,
  `TypeError` and `RuntimeError` propagate; entities turn them into
  `ServiceValidationError`.
- Never catch a transport error or retry.
- A catalog helper may raise `RuntimeError` only to refuse a command whose
  input is unknown. Example: `_set_timeout` in the CPL03-LB catalog refuses
  until the device has reported its configuration. It must never infer or
  substitute that input.

### Availability

- Use `supported=observed_mode_in(lambda d: d.work_mode, "mode", ...)` for
  readings that exist only in some modes. An unknown mode keeps them available.
- Commands use strict checks, such as
  `supported=lambda d: d.supports_x is True` or
  `supported=lambda d: d.work_mode == "x"`.
- Use the library's `supports_*` properties for firmware gates. If the library
  enforces a gate without exposing it, mirror its exact rule in one private
  helper (see `_random_offset_supported` in the CPL03-LB catalog) and propose
  a library capability property.
- Never hide valid readings because the firmware is unknown or old.

### Keys and names

- `key` forms the unique ID `<network>:<dev_eui>:<key>` and must never change.
  Use snake_case, unique within the catalog and across platforms. For example,
  LSE01 has a `reported_work_mode` sensor and a `work_mode` select.
- `battery`, `rssi` and `snr` are reserved. `sensor.py` adds them for every
  device.
- Always set `name=` (the translation script requires it) and normally use
  `translation_key=key`.
- The translated name overrides `name=` and determines the entity ID
  (`sensor.<device>_<name>`). Before reusing an existing `translation_key`,
  check that its English name, German name and states fit this device.
  Otherwise add a new key; use the `<pkg>_` prefix if the meaning or states are
  model-specific (e.g. `cpl03lb_work_mode`).

### Defaults and categories

Enabled by default:

- primary readings;
- battery voltage;
- the reported work mode;
- the firmware version;
- user-facing controls.

Disabled (`entity_registry_enabled_default=False`):

- raw values;
- flags and selectors;
- `supports_*` capabilities;
- identifiers;
- optional external probes.

Entity categories:

- `EntityCategory.DIAGNOSTIC` for diagnostics, capabilities and request
  buttons;
- `EntityCategory.CONFIG` for settings.

### Units and state classes

- Use Home Assistant device classes and units, and
  `SensorStateClass.MEASUREMENT` for readings.
- Counters use `TOTAL_INCREASING`. If the library says that counts may be
  partial or reset, add `cumulative=lambda d: ...`.
- Enum sensors need:
  - `device_class=SensorDeviceClass.ENUM`;
  - `options=[...]`, containing exactly the library strings;
  - `state` translations.

### Battery

- Never derive a battery percentage from voltage.
- Add the class to the battery `isinstance` tuple in `sensor.py` only if the
  device is battery-powered. The battery percentage then comes from LoRaWAN
  device-status reports.

### Actions

```python
ActionSpec(
    name="<pkg>_set_x",
    schema={
        vol.Required("value"): strict_integer(0, 65535),
        vol.Required("enabled"): strict_boolean,
    },
    command=lambda device, data: device.async_set_x(data["enabled"], data["value"]),
)
```

`actions.py` adds `device_id` and registers the service
`dragino_lorawan.<name>`. For each action:

- add a block to `services.yaml`. It needs `device_id` with a device selector
  filtered to `integration: dragino_lorawan`, and one selector per field whose
  ranges match the schema;
- add a `services` entry to `strings.json`, `en.json` and `de.json`.

### Translations

`script/sync_catalog_translations.py` rewrites a whole file whenever it adds a
key. It expands the compact one-line service fields and escapes every German
umlaut. It also writes English names into `de.json`. So:

1. Add entries by hand, in the existing format, at the end of each platform
   section (`sensor`, `binary_sensor`, ...). Add service entries in the
   existing compact style.
2. Keep `translations/en.json` identical to `strings.json`.
3. Write real German in `de.json`, with UTF-8 umlauts and not `\u` escapes.
   Reuse established terms such as "Meldeintervall" (reporting interval),
   "Batteriespannung" (battery voltage) and "Betriebsmodus" (work mode).
4. Verify with `uv run python script/sync_catalog_translations.py --check`.

If you run the generator without `--check`, revert every unrelated
reformatting before you hand off.

## 8. Tests and validation

Put all device-specific tests in `tests/test_catalog_<pkg>.py` and follow
[the LDDS75 test](../../../tests/test_catalog_ldds75.py). Use:

- a `descriptor` fixture built from `<Class>.identifiers["tts"]`, or from
  `["chirpstack"]` if there is no TTS identity;
- a `setup_device` fixture using `entity_registry_enabled_by_default`;
- a `catalog_id(platform, key)` helper that resolves entities by unique ID.

Emit uplinks with `mock_connection.emit(UplinkEvent(...))`, and assert
downlinks through `mock_connection.downlinks.values()` (`.data.hex()`,
`.f_port`, `.confirmed`).

Cover:

- every entity from at least one vendor payload, with exact states and units;
- unknown before the first uplink;
- mode-dependent availability and mode changes;
- capability gating with unknown, old and new firmware;
- exact downlink bytes, port and confirmation for each control;
- write-only state staying unknown, with `last_requested`;
- readback only after a reported uplink;
- local validation errors sending nothing;
- a transport failure (`patch.object(mock_connection, "async_send_downlink", side_effect=DownlinkError(...))`)
  raising `HomeAssistantError` without changing state;
- every action's schema bounds, its downlink, and its rejection on the wrong
  model or mode;
- event firing once per new occurrence.

Register the device in the shared tests:

- `tests/const.py`: the `MODELS` entry drives config-flow discovery for every
  identity.
- `tests/test_sensor.py`: add `test_<pkg>_sensors`, parametrized over
  `<Class>.identifiers`, and `tests/fixtures/<pkg>.json`:

  ```json
  {
    "model": "<Class>",
    "f_port": 2,
    "payload": "<hex>",
    "expected": {"<entity_id suffix>": <state>}
  }
  ```

- `tests/test_battery.py`: for battery-powered devices with a TTS identity,
  add the class to the params and a `(f_port, hex)` payload keyed by its TTS
  model ID.

Do not reuse payloads from another model.

Home Assistant does not run natively on Windows; run tests on Linux or in WSL.
From a Windows checkout, the repo `.venv` is a Windows venv, so point uv at a
Linux environment, for example:

```sh
export UV_PROJECT_ENVIRONMENT=$HOME/.cache/dragino-ha
uv sync --frozen --group dev
uv run --no-sync python script/prepare_tests.py
uv run --no-sync pytest tests/test_catalog_<pkg>.py tests/test_sensor.py tests/test_battery.py tests/test_config_flow.py -q
```

When calling this through `wsl.exe` from PowerShell, use single quotes so that
`$HOME` is not expanded on the Windows side.

Then run the CI steps from
[ci.yml](../../../.github/workflows/ci.yml):

```sh
uv run --no-sync python script/check_release_versions.py
uv run --no-sync python script/sync_catalog_translations.py --check
uv run --no-sync pytest --disable-socket --allow-unix-socket --cov=custom_components --cov-report=term-missing
uv run --no-sync ruff check custom_components tests script
uv run --no-sync ruff format --check custom_components tests script
```

The Ruff and script checks also run natively on Windows. CI runs hassfest and
HACS only; they validate `services.yaml`, the translations and the manifest.
Report which checks ran locally and which ones remain for CI. Install nothing
unless a command fails because a dependency is missing.

Before submitting a PR, verify the integration in a real Home Assistant
instance with the actual device:

- discovery;
- entity states against the device's own readings;
- each control's downlink, and its readback where reported.

Record the model, firmware version, network server, the behavior you tested and
the results in the handoff. Automated tests do not replace this check. If the
device is unavailable, do not submit the PR until the hardware verification is
complete.

Get the device owner's authorization before sending any downlink or changing
the configuration, and restore any settings you changed during testing.

Before handoff, compare the changed files with the ownership table. There must
be no formatter churn, translation reformatting, other-device edits, version
bumps or lockfile changes.

## 9. Documentation and handoff

Write `docs/devices/<pkg>.md` in the style of the existing guides:

1. `# <MODEL>`
2. A one-line description, followed by
   `Works with ChirpStack and TTN/TTS. For setup and general behavior, see the [README](../../README.md).`
   List only the backends that are in `identifiers`.
3. Optional: `## Work modes`, with a table (Mode | Name | Use) and how to
   switch modes.
4. `## Entities`, split into "Enabled by default:" and "Disabled by default:"
   tables (Entity | Notes). Use the English entity names and note units,
   modes, firmware minimums and sentinels.
5. `## Controls`, with a table (Entity | Notes) giving ranges, modes and
   whether each value is reported back. If there are actions, add
   `### Actions` with one bullet per `dragino_lorawan.<name>` service.
6. A final sentence listing the features that are not available.

Add one alphabetical row to the README "Supported devices" table:

```markdown
| [<MODEL>](https://github.com/tomfrenzel/home-assistant-dragino-lorawan/blob/main/docs/devices/<pkg>.md) | ChirpStack, TTN/TTS |
```

In the second column, `chirpstack` maps to ChirpStack and `tts` to TTN/TTS.

Do not send downlinks, reset counters, change modes or power settings, publish
anything or create releases without explicit authorization. Commit, push and
open a PR only when authorized. Use a Conventional Commit title and the
required co-author trailer; PRs are squash-merged.

Return a concise handoff:

1. The device, branch and base revision, and the library version.
2. The changed files.
3. The entities, controls and actions added, and what is not exposed.
4. The validation commands that actually ran and their results, and which
   checks remain for CI.
5. Real-device verification: the model, firmware, network server and results.
   Never invent any of these.
6. Confirmation that the PR depends only on `main`. Flag shared-file rebases
   and any blocked library or generic prerequisite.
7. A short PR description and a one-line Conventional Commit subject.

Example assignment:

> Use dragino-ha-device-support to add the LDS03A to the Home Assistant
> integration. Work only in your assigned branch/worktree from main and return
> a separately mergeable PR handoff.
