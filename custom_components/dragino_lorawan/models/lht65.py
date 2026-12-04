"""Original LHT65 supplementary entities, without variant protocol assumptions."""

from collections.abc import Callable

from homeassistant.components.binary_sensor import BinarySensorDeviceClass
from homeassistant.components.number import NumberMode
from homeassistant.const import EntityCategory, UnitOfTime

from dragino_lorawan import LHT65

from ..model_entities import (
    BinarySpec,
    NumberSpec,
    SelectSpec,
    SensorSpec,
    observed_mode_in,
)

DEVICE_TYPE = LHT65

_MODES = {
    "ds18b20": (1, None),
    "illuminance": (5, None),
    "ds18b20_timestamp": (9, None),
    "interrupt_both_edges": (4, 1),
    "interrupt_falling": (4, 2),
    "interrupt_rising": (4, 3),
    "count_falling": (8, 0),
    "count_rising": (8, 1),
}


def _modes(*modes: int) -> Callable[[LHT65], bool]:
    return observed_mode_in(lambda d: d.external_sensor_mode, *modes)


SPECS = (
    *(
        BinarySpec(
            key=key,
            translation_key=key,
            name=name,
            value=value,
            supported=supported,
            entity_category=EntityCategory.DIAGNOSTIC,
            entity_registry_enabled_default=False,
            device_class=(
                BinarySensorDeviceClass.PROBLEM
                if key == "external_sensor_disconnected"
                else None
            ),
        )
        for key, name, value, supported in (
            ("external_input", "External input", lambda d: d.external_input, _modes(4)),
            (
                "external_interrupt",
                "External interrupt",
                lambda d: d.external_interrupt,
                _modes(4),
            ),
            (
                "external_sensor_disconnected",
                "External sensor disconnected",
                lambda d: d.external_sensor_disconnected,
                None,
            ),
            (
                "time_sync_succeeded",
                "Time synchronization succeeded",
                lambda d: d.time_sync_succeeded,
                _modes(9),
            ),
            (
                "time_sync_requested",
                "Time synchronization requested",
                lambda d: d.time_sync_requested,
                _modes(9),
            ),
            (
                "supports_external_modes",
                "Supports external modes",
                lambda d: d.supports_external_modes,
                None,
            ),
            (
                "supports_extended_external_modes",
                "Supports extended external modes",
                lambda d: d.supports_extended_external_modes,
                None,
            ),
        )
    ),
    *(
        SensorSpec(
            key=key,
            translation_key=key,
            name=name,
            value=value,
            supported=supported,
            entity_category=EntityCategory.DIAGNOSTIC,
            # The reported external sensor mode is this model's work mode.
            entity_registry_enabled_default=key == "reported_external_sensor_mode",
        )
        for key, name, value, supported in (
            (
                "reported_battery_status",
                "Reported battery status",
                lambda d: d.reported_battery_status,
                None,
            ),
            (
                "reported_external_sensor_mode",
                "Reported external sensor mode",
                lambda d: d.external_sensor_mode,
                None,
            ),
            (
                "device_time_seconds",
                "Device time seconds",
                lambda d: d.device_time_seconds,
                _modes(9),
            ),
        )
    ),
    NumberSpec(
        key="reporting_interval",
        translation_key="reporting_interval",
        name="Reporting interval",
        native_min_value=1,
        native_max_value=0xFFFFFF,
        native_step=1,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        mode=NumberMode.BOX,
        entity_category=EntityCategory.CONFIG,
        command=lambda d, v: d.async_set_reporting_interval(v),
    ),
    NumberSpec(
        key="set_adc_mode_power_duration",
        translation_key="set_adc_mode_power_duration",
        name="Set ADC mode power duration",
        native_min_value=0,
        native_max_value=0xFFFF,
        native_step=1,
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        mode=NumberMode.BOX,
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
        supported=lambda d: d.supports_external_modes is True,
        command=lambda d, v: d.async_set_external_sensor_mode(6, v),
    ),
    NumberSpec(
        key="set_external_count",
        translation_key="set_external_count",
        name="Set external count",
        native_min_value=0,
        native_max_value=0xFFFF,
        native_step=1,
        mode=NumberMode.BOX,
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
        value=lambda d: d.external_count if d.external_sensor_mode == 7 else None,
        supported=lambda d: d.external_sensor_mode == 7,
        command=lambda d, v: d.async_set_count(v),
    ),
    SelectSpec(
        key="external_sensor_mode",
        translation_key="external_sensor_mode",
        name="External sensor mode",
        options=tuple(_MODES),
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
        value=lambda d: next(
            (
                name
                for name, (mode, parameter) in _MODES.items()
                if mode == d.external_sensor_mode and parameter is None
            ),
            None,
        ),
        command=lambda d, v: d.async_set_external_sensor_mode(*_MODES[v]),
    ),
)
