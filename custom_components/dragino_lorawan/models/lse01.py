"""LSE01 raw measurements, capabilities and firmware-gated mode control."""

from homeassistant.components.sensor import SensorStateClass
from homeassistant.const import EntityCategory, UnitOfTime

from dragino_lorawan import LSE01

from ..model_entities import (
    BinarySpec,
    NumberSpec,
    SelectSpec,
    SensorSpec,
    SwitchSpec,
    observed_mode_in,
)

DEVICE_TYPE = LSE01
_RAW_MODE = observed_mode_in(lambda device: device.work_mode, "raw")
SPECS: tuple[
    SensorSpec[LSE01]
    | BinarySpec[LSE01]
    | NumberSpec[LSE01]
    | SwitchSpec[LSE01]
    | SelectSpec[LSE01],
    ...,
] = (
    SensorSpec(
        key="reported_work_mode",
        translation_key="reported_work_mode",
        name="Reported work mode",
        entity_category=EntityCategory.DIAGNOSTIC,
        value=lambda device: device.work_mode,
    ),
    SensorSpec(
        key="interrupt_flags",
        translation_key="interrupt_flags",
        name="Interrupt flags",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value=lambda device: device.interrupt_flags,
    ),
    BinarySpec(
        key="sensor_flag",
        translation_key="sensor_flag",
        name="Sensor detected flag",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value=lambda device: device.sensor_flag,
    ),
    BinarySpec(
        key="supports_raw_mode",
        translation_key="supports_raw_mode",
        name="Supports raw mode",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value=lambda device: device.supports_raw_mode,
    ),
    SensorSpec(
        key="soil_dielectric_constant",
        translation_key="soil_dielectric_constant",
        name="Soil dielectric constant",
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda device: device.soil_dielectric_constant,
        supported=_RAW_MODE,
    ),
    SensorSpec(
        key="raw_soil_moisture",
        translation_key="raw_soil_moisture",
        name="Raw soil moisture",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda device: device.raw_soil_moisture,
        supported=_RAW_MODE,
    ),
    SensorSpec(
        key="raw_soil_conductivity",
        translation_key="raw_soil_conductivity",
        name="Raw soil conductivity",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda device: device.raw_soil_conductivity,
        supported=_RAW_MODE,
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
    SelectSpec(
        key="work_mode",
        translation_key="work_mode",
        name="Work mode",
        entity_category=EntityCategory.CONFIG,
        options=("calibrated", "raw"),
        value=lambda device: device.work_mode,
        supported=lambda device: device.supports_raw_mode is True,
        command=lambda device, option: device.async_set_work_mode(
            {"calibrated": 0, "raw": 1}[option]
        ),
    ),
)
