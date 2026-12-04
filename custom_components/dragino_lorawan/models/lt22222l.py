"""LT22222-L supplementary diagnostics and safely independent commands."""

from homeassistant.components.number import NumberMode
from homeassistant.const import EntityCategory, UnitOfElectricPotential, UnitOfTime

from dragino_lorawan import LT22222L

from ..model_entities import (
    BinarySpec,
    ButtonSpec,
    NumberSpec,
    SelectSpec,
    SensorSpec,
    SwitchSpec,
    observed_mode_in,
)

DEVICE_TYPE = LT22222L

_MODES = {
    "analog_digital_inputs": 1,
    "dual_digital_count": 2,
    "digital_count_current": 3,
    "digital_voltage_count": 4,
    "analog_digital_count": 5,
}

_DIGITAL_TRIGGERS = {
    "disabled": (False, False),
    "di1": (True, False),
    "di2": (False, True),
    "both": (True, True),
}

SPECS = (
    *(
        SensorSpec(
            key=key,
            translation_key=key,
            name=name,
            value=value,
            entity_category=EntityCategory.DIAGNOSTIC,
            entity_registry_enabled_default=key == "reported_work_mode",
        )
        for key, name, value in (
            ("reported_work_mode", "Reported work mode", lambda d: d.mode),
            ("frequency_band", "Frequency band", lambda d: d.frequency_band),
            ("sub_band", "Sub-band", lambda d: d.sub_band),
            (
                "analog_trigger_enabled_flags",
                "Analog trigger enabled flags",
                lambda d: d.analog_trigger_enabled_flags,
            ),
            (
                "analog_trigger_occurrence_flags",
                "Analog trigger occurrence flags",
                lambda d: d.analog_trigger_occurrence_flags,
            ),
            (
                "digital_trigger_enabled_flags",
                "Digital trigger enabled flags",
                lambda d: d.digital_trigger_enabled_flags,
            ),
            (
                "digital_trigger_occurrence_flags",
                "Digital trigger occurrence flags",
                lambda d: d.digital_trigger_occurrence_flags,
            ),
        )
    ),
    *(
        BinarySpec(
            key=key,
            translation_key=key,
            name=name,
            value=value,
            supported=supported,
            entity_category=EntityCategory.DIAGNOSTIC,
            entity_registry_enabled_default=False,
        )
        for key, name, value, supported in (
            (
                "first_after_join",
                "First after join",
                lambda d: d.first_after_join,
                observed_mode_in(lambda d: d.mode, 2, 3, 4, 5),
            ),
            (
                "supports_long_latch",
                "Supports long output latch",
                lambda d: d.supports_long_latch,
                None,
            ),
            (
                "supports_saved_outputs",
                "Supports saved outputs",
                lambda d: d.supports_saved_outputs,
                None,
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
        value=lambda d: d.reporting_interval_seconds,
        command=lambda d, v: d.async_set_reporting_interval(v),
    ),
    *(
        NumberSpec(
            key=key,
            translation_key=key,
            name=name,
            native_min_value=minimum,
            native_max_value=maximum,
            native_step=1,
            native_unit_of_measurement=unit,
            mode=NumberMode.BOX,
            entity_category=EntityCategory.CONFIG,
            entity_registry_enabled_default=False,
            command=command,
            supported=supported,
        )
        for key, name, minimum, maximum, unit, command, supported in (
            (
                "trigger_interval",
                "Trigger interval",
                6,
                0xFFFF,
                UnitOfTime.MINUTES,
                lambda d, v: d.async_set_trigger_interval(v),
                None,
            ),
            (
                "save_interval",
                "Flash save interval",
                30,
                0xFFFFFF,
                UnitOfTime.SECONDS,
                lambda d, v: d.async_set_save_interval(v),
                lambda d: d.supports_saved_outputs is True,
            ),
        )
    ),
    *(
        NumberSpec(
            key=f"set_digital_count_{channel}",
            translation_key=f"set_digital_count_{channel}",
            name=f"Set digital count {channel}",
            native_min_value=0,
            native_max_value=0xFFFFFFFF,
            native_step=1,
            mode=NumberMode.BOX,
            entity_category=EntityCategory.CONFIG,
            entity_registry_enabled_default=False,
            value=lambda d, channel=channel: d.digital_counts[channel],
            supported=lambda d, channel=channel: (
                d.mode in (2, 3, 4, 5) if channel == 1 else d.mode == 2
            ),
            command=lambda d, v, channel=channel: d.async_set_count(channel, v),
        )
        for channel in (1, 2)
    ),
    NumberSpec(
        key="set_voltage_count",
        translation_key="set_voltage_count",
        name="Set voltage count",
        native_min_value=0,
        native_max_value=0xFFFFFFFF,
        native_step=1,
        mode=NumberMode.BOX,
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
        value=lambda d: d.voltage_count,
        supported=lambda d: d.mode == 4,
        command=lambda d, v: d.async_set_count(3, v),
    ),
    *(
        NumberSpec(
            key=f"set_voltage_count_threshold_{direction}",
            translation_key=f"set_voltage_count_threshold_{direction}",
            name=f"Set voltage count threshold {direction}",
            native_min_value=0,
            native_max_value=0xFFFF,
            native_step=1,
            native_unit_of_measurement=UnitOfElectricPotential.MILLIVOLT,
            mode=NumberMode.BOX,
            entity_category=EntityCategory.CONFIG,
            entity_registry_enabled_default=False,
            supported=lambda d: d.mode == 4,
            command=lambda d, v, above=above: d.async_set_voltage_count_threshold(
                v, above
            ),
        )
        for direction, above in (("above", True), ("below", False))
    ),
    SelectSpec(
        key="digital_triggers",
        translation_key="digital_triggers",
        name="Digital trigger inputs",
        options=tuple(_DIGITAL_TRIGGERS),
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
        value=lambda d: next(
            (
                name
                for name, (di1, di2) in _DIGITAL_TRIGGERS.items()
                if int(di1) | (int(di2) << 1) == d.digital_trigger_enabled_flags
            ),
            None,
        ),
        command=lambda d, v: d.async_set_digital_triggers(*_DIGITAL_TRIGGERS[v]),
    ),
    SelectSpec(
        key="work_mode",
        translation_key="work_mode",
        name="Work mode",
        options=tuple(_MODES),
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
        value=lambda d: next(
            (name for name, mode in _MODES.items() if mode == d.mode), None
        ),
        command=lambda d, v: d.async_set_work_mode(_MODES[v]),
    ),
    SwitchSpec(
        key="trigger_mode",
        translation_key="trigger_mode",
        name="Supplemental trigger mode",
        entity_category=EntityCategory.CONFIG,
        entity_registry_enabled_default=False,
        value=lambda d: d.trigger_mode_enabled,
        command=lambda d, v: d.async_set_trigger_mode(v),
    ),
    *(
        ButtonSpec(
            key=key,
            translation_key=key,
            name=name,
            entity_category=EntityCategory.CONFIG,
            command=command,
            supported=supported,
        )
        for key, name, command, supported in (
            (
                "request_device_status",
                "Request device status",
                lambda d: d.async_request_device_status(),
                None,
            ),
            (
                "request_live_data",
                "Request live data",
                lambda d: d.async_request_live_data(),
                None,
            ),
            (
                "request_trigger_settings",
                "Request trigger settings",
                lambda d: d.async_request_trigger_settings(),
                None,
            ),
            (
                "clear_counts",
                "Clear counts",
                lambda d: d.async_clear_counts(),
                lambda d: d.mode in (2, 3, 4, 5),
            ),
        )
    ),
)
