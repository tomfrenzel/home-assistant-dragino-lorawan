"""LHT52 reported diagnostics and validated application commands."""

from homeassistant.const import EntityCategory, UnitOfTime

from dragino_lorawan import LHT52

from ..model_entities import ButtonSpec, NumberSpec, SensorSpec, SwitchSpec

DEVICE_TYPE = LHT52
SPECS: tuple[
    SensorSpec[LHT52] | NumberSpec[LHT52] | SwitchSpec[LHT52] | ButtonSpec[LHT52],
    ...,
] = (
    SensorSpec(
        key="external_sensor_type",
        translation_key="external_sensor_type",
        name="External sensor type",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value=lambda device: device.external_sensor_type,
    ),
    SensorSpec(
        key="external_sensor_raw",
        translation_key="external_sensor_raw",
        name="External sensor raw value",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value=lambda device: device.external_sensor_raw,
    ),
    SensorSpec(
        key="device_time_seconds",
        translation_key="device_time_seconds",
        name="Device sampling time",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        value=lambda device: device.device_time_seconds,
    ),
    SensorSpec(
        key="external_sensor_id",
        translation_key="external_sensor_id",
        name="External sensor ID",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value=lambda device: device.external_sensor_id,
    ),
    SensorSpec(
        key="sensor_model",
        translation_key="sensor_model",
        name="Sensor model identifier",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value=lambda device: device.sensor_model,
    ),
    SensorSpec(
        key="frequency_band",
        translation_key="frequency_band",
        name="Frequency band identifier",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value=lambda device: device.frequency_band,
    ),
    SensorSpec(
        key="sub_band",
        translation_key="sub_band",
        name="Sub-band identifier",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value=lambda device: device.sub_band,
    ),
    NumberSpec(
        key="reporting_interval",
        translation_key="reporting_interval",
        name="Reporting interval",
        entity_category=EntityCategory.CONFIG,
        native_min_value=1,
        native_max_value=16777215,
        native_step=1,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        command=lambda device, value: device.async_set_reporting_interval(value),
    ),
    SwitchSpec(
        key="confirmed_uplinks",
        translation_key="confirmed_uplinks",
        name="Confirmed uplinks",
        entity_category=EntityCategory.CONFIG,
        command=lambda device, enabled: device.async_set_confirmed_uplinks(enabled),
    ),
    ButtonSpec(
        key="request_device_status",
        translation_key="request_device_status",
        name="Request device status",
        entity_category=EntityCategory.DIAGNOSTIC,
        command=lambda device: device.async_request_device_status(),
    ),
    ButtonSpec(
        key="request_external_sensor_id",
        translation_key="request_external_sensor_id",
        name="Request external sensor ID",
        entity_category=EntityCategory.DIAGNOSTIC,
        command=lambda device: device.async_request_external_sensor_id(),
    ),
)
