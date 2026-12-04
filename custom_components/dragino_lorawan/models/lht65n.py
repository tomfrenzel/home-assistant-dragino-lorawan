"""LHT65N supplementary entities using its independent typed model."""

from collections.abc import Callable

from homeassistant.components.binary_sensor import BinarySensorDeviceClass
from homeassistant.components.number import NumberMode
from homeassistant.const import EntityCategory, UnitOfTemperature, UnitOfTime

from dragino_lorawan import LHT65N

from ..model_entities import (
    BinarySpec,
    ButtonSpec,
    NumberSpec,
    SelectSpec,
    SensorSpec,
    SwitchSpec,
    observed_mode_in,
)

DEVICE_TYPE = LHT65N

_MODES = {
    "ds18b20": (1, None),
    "tmp117": (2, None),
    "ds18b20_timestamp": (9, None),
    "interrupt_both_edges": (4, 1),
    "interrupt_falling": (4, 2),
    "interrupt_rising": (4, 3),
    "count_falling": (8, 0),
    "count_rising": (8, 1),
}


def _modes(*modes: int) -> Callable[[LHT65N], bool]:
    return observed_mode_in(lambda d: d.external_sensor_type, *modes)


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
                _modes(1, 2, 9, 10, 11),
            ),
            (
                "time_sync_ok",
                "Time synchronization flag",
                lambda d: d.time_sync_ok,
                _modes(9, 10),
            ),
            (
                "time_sync_requested",
                "Time synchronization requested",
                lambda d: d.time_sync_requested,
                _modes(9, 10),
            ),
            (
                "supports_external_modes",
                "Supports external modes",
                lambda d: d.supports_external_modes,
                None,
            ),
            (
                "supports_alarm_configuration",
                "Supports alarm configuration",
                lambda d: d.supports_alarm_configuration,
                None,
            ),
            (
                "supports_additional_probe_ids",
                "Supports additional probe identifiers",
                lambda d: d.supports_additional_probe_ids,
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
            native_unit_of_measurement=unit,
            supported=_modes(9, 10) if key == "device_time_seconds" else None,
            entity_category=EntityCategory.DIAGNOSTIC,
            # The reported external sensor type is this model's work mode.
            entity_registry_enabled_default=key == "external_sensor_type",
        )
        for key, name, value, unit in (
            (
                "reported_battery_status",
                "Reported battery status",
                lambda d: d.reported_battery_status,
                None,
            ),
            (
                "external_sensor_type",
                "Reported external sensor type",
                lambda d: d.external_sensor_type,
                None,
            ),
            (
                "external_status_flags",
                "External status flags",
                lambda d: d.external_status_flags,
                None,
            ),
            (
                "device_time_seconds",
                "Device time seconds",
                lambda d: d.device_time_seconds,
                None,
            ),
            ("sensor_model", "Sensor model", lambda d: d.sensor_model, None),
            ("frequency_band", "Frequency band", lambda d: d.frequency_band, None),
            ("sub_band", "Sub-band", lambda d: d.sub_band, None),
            (
                "ds18b20_sensor_id",
                "DS18B20 sensor identifier",
                lambda d: d.ds18b20_sensor_id,
                None,
            ),
            (
                "sht31_sensor_id",
                "SHT31 sensor identifier",
                lambda d: d.sht31_sensor_id,
                None,
            ),
            (
                "tmp117_sensor_id",
                "TMP117 sensor identifier",
                lambda d: d.tmp117_sensor_id,
                None,
            ),
            ("alarm_mode", "Alarm mode", lambda d: d.alarm_mode, None),
            (
                "alarm_sample_interval_seconds",
                "Alarm sample interval",
                lambda d: d.alarm_sample_interval_seconds,
                UnitOfTime.SECONDS,
            ),
            (
                "alarm_low_temperature",
                "Alarm low temperature",
                lambda d: d.alarm_low_temperature,
                UnitOfTemperature.CELSIUS,
            ),
            (
                "alarm_high_temperature",
                "Alarm high temperature",
                lambda d: d.alarm_high_temperature,
                UnitOfTemperature.CELSIUS,
            ),
            (
                "alarm_fluctuation_degrees",
                "Alarm fluctuation",
                lambda d: d.alarm_fluctuation_degrees,
                UnitOfTemperature.CELSIUS,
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
        command=lambda d, v: d.async_set_external_sensor_mode(6, v),
    ),
    NumberSpec(
        key="set_external_count",
        translation_key="set_external_count",
        name="Set external count",
        native_min_value=0,
        native_max_value=0xFFFFFFFF,
        native_step=1,
        mode=NumberMode.BOX,
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
        value=lambda d: d.external_count if d.external_sensor_type == 8 else None,
        supported=lambda d: (
            d.external_sensor_type == 8 and d.supports_external_modes is True
        ),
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
                if mode == d.external_sensor_type and parameter is None
            ),
            None,
        ),
        command=lambda d, v: d.async_set_external_sensor_mode(*_MODES[v]),
    ),
    *(
        SwitchSpec(
            key=key,
            translation_key=key,
            name=name,
            entity_category=EntityCategory.CONFIG,
            entity_registry_enabled_default=False,
            command=command,
            supported=supported,
        )
        for key, name, command, supported in (
            (
                "time_sync",
                "Time synchronization",
                lambda d, v: d.async_set_time_sync(v),
                None,
            ),
            (
                "probe_id_reporting",
                "DS18B20 identifier reporting",
                lambda d, v: d.async_set_probe_id_reporting(v),
                lambda d: d.external_sensor_type in (1, 9),
            ),
            (
                "sht31_id_reporting",
                "SHT31 identifier reporting",
                lambda d, v: d.async_set_sht31_id_reporting(v),
                lambda d: (
                    d.external_sensor_type == 11
                    and d.supports_additional_probe_ids is True
                ),
            ),
            (
                "tmp117_id_reporting",
                "TMP117 identifier reporting",
                lambda d, v: d.async_set_tmp117_id_reporting(v),
                lambda d: (
                    d.external_sensor_type in (2, 10)
                    and d.supports_additional_probe_ids is True
                ),
            ),
        )
    ),
    ButtonSpec(
        key="request_alarm_configuration",
        translation_key="request_alarm_configuration",
        name="Request alarm configuration",
        entity_category=EntityCategory.CONFIG,
        supported=lambda d: d.supports_alarm_configuration is True,
        command=lambda d: d.async_request_alarm_configuration(),
    ),
)
