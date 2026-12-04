"""CPL03-LB reported diagnostics and conservatively mapped commands."""

from collections.abc import Callable

from homeassistant.components.sensor import SensorStateClass
from homeassistant.const import EntityCategory, UnitOfTime

from dragino_lorawan import CPL03LB

from ..model_entities import (
    BinarySpec,
    ButtonSpec,
    NumberSpec,
    SelectSpec,
    SensorSpec,
    SwitchSpec,
    observed_mode_in,
)

DEVICE_TYPE = CPL03LB


def _random_offset_supported(device: CPL03LB) -> bool:
    """Require a recognized reported version, just as the library does."""
    version = device.firmware_version
    if version is None:
        return False
    parts = version.split(".")
    return (
        len(parts) == 3
        and all(part.isdecimal() for part in parts)
        and tuple(map(int, parts)) >= (1, 1, 4)
    )


async def _set_timeout(device: CPL03LB, seconds: int) -> None:
    """Preserve the reported electrical selector, never infer it."""
    monitored_open = device.timeout_alarm_monitored_open
    if monitored_open is None:
        raise RuntimeError("Request configuration before changing the timeout")
    await device.async_set_timeout_alarm(monitored_open, seconds)


def _modes(*modes: str) -> Callable[[CPL03LB], bool]:
    """Live fields apply only to the observed work modes that supply them."""
    return observed_mode_in(lambda d: d.work_mode, *modes)


SPECS = (
    SensorSpec[CPL03LB](
        key="pa8_to_pa4_count",
        name="PA8 to PA4 count",
        translation_key="pa8_to_pa4_count",
        value=lambda d: d.pa8_to_pa4_count,
        state_class=SensorStateClass.TOTAL_INCREASING,
        cumulative=lambda d: d.counts_are_cumulative,
        supported=_modes("people"),
    ),
    SensorSpec[CPL03LB](
        key="pa4_to_pa8_count",
        name="PA4 to PA8 count",
        translation_key="pa4_to_pa8_count",
        value=lambda d: d.pa4_to_pa8_count,
        state_class=SensorStateClass.TOTAL_INCREASING,
        cumulative=lambda d: d.counts_are_cumulative,
        supported=_modes("people"),
    ),
    *(
        SensorSpec[CPL03LB](
            key=key,
            name=name,
            translation_key=key,
            value=value,
            supported=supported,
            entity_category=EntityCategory.DIAGNOSTIC,
            entity_registry_enabled_default=False,
        )
        for key, name, value, supported in (
            (
                "device_time_seconds",
                "Device time seconds",
                lambda d: d.device_time_seconds,
                _modes("cpl01", "people"),
            ),
            (
                "calculate_flag",
                "Calculation flag",
                lambda d: d.calculate_flag,
                _modes("cpl03", "people"),
            ),
            (
                "trigger1_mode",
                "Trigger 1 mode",
                lambda d: d.trigger1_mode,
                _modes("cpl01"),
            ),
            (
                "roc_flags",
                "Report on change flags",
                lambda d: d.roc_flags,
                _modes("cpl03"),
            ),
            (
                "roc_byte",
                "Report on change byte",
                lambda d: d.roc_byte,
                _modes("cpl03"),
            ),
            (
                "interrupt_reserved_hex",
                "Interrupt reserved bytes",
                lambda d: d.interrupt_reserved_hex,
                _modes("interrupt"),
            ),
            (
                "sensor_model",
                "Sensor model identifier",
                lambda d: d.sensor_model,
                None,
            ),
            (
                "frequency_band",
                "Frequency band identifier",
                lambda d: d.frequency_band,
                None,
            ),
            ("sub_band", "Sub-band identifier", lambda d: d.sub_band, None),
            (
                "pa8_trigger_selector",
                "PA8 trigger selector",
                lambda d: d.pa8_trigger_selector,
                None,
            ),
            (
                "pa4_trigger_selector",
                "PA4 trigger selector",
                lambda d: d.pa4_trigger_selector,
                None,
            ),
            (
                "pb15_trigger_selector",
                "PB15 trigger selector",
                lambda d: d.pb15_trigger_selector,
                None,
            ),
        )
    ),
    *(
        BinarySpec[CPL03LB](
            key=key,
            name=name,
            translation_key=key,
            value=value,
            supported=supported,
            entity_category=EntityCategory.DIAGNOSTIC,
            entity_registry_enabled_default=False,
        )
        for key, name, value, supported in (
            (
                "supports_interrupt_mode",
                "Interrupt mode firmware support",
                lambda d: d.supports_interrupt_mode,
                None,
            ),
            (
                "supports_report_on_change",
                "Report on change firmware support",
                lambda d: d.supports_report_on_change,
                None,
            ),
            (
                "supports_people_counting",
                "People counting firmware support",
                lambda d: d.supports_people_counting,
                None,
            ),
            (
                "counts_are_cumulative",
                "Counts are cumulative",
                lambda d: d.counts_are_cumulative,
                _modes("cpl01", "cpl03", "people"),
            ),
            (
                "tdc_interval",
                "Periodic report",
                lambda d: d.tdc_interval,
                _modes("cpl01", "cpl03", "people"),
            ),
            (
                "pa8_triggered",
                "PA8 triggered",
                lambda d: d.pa8_triggered,
                _modes("interrupt"),
            ),
            (
                "pa4_triggered",
                "PA4 triggered",
                lambda d: d.pa4_triggered,
                _modes("interrupt"),
            ),
            (
                "pb15_triggered",
                "PB15 triggered",
                lambda d: d.pb15_triggered,
                _modes("interrupt"),
            ),
            (
                "timeout_alarm_enabled",
                "Timeout alarm configured",
                lambda d: d.timeout_alarm_enabled,
                None,
            ),
        )
    ),
    NumberSpec[CPL03LB](
        key="reporting_interval",
        name="Reporting interval",
        translation_key="reporting_interval",
        command=lambda d, v: d.async_set_reporting_interval(v),
        value=lambda d: d.reporting_interval_seconds,
        native_min_value=1,
        native_max_value=0xFFFFFF,
        native_step=1,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        entity_category=EntityCategory.CONFIG,
    ),
    NumberSpec[CPL03LB](
        key="power_output_duration",
        name="5 V output duration",
        translation_key="power_output_duration",
        command=lambda d, v: d.async_set_power_output_duration(v),
        native_min_value=0,
        native_max_value=0xFFFF,
        native_step=1,
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        entity_category=EntityCategory.CONFIG,
    ),
    NumberSpec[CPL03LB](
        key="random_time_offset",
        name="Random time offset",
        translation_key="random_time_offset",
        command=lambda d, v: d.async_set_random_time_offset(v),
        supported=_random_offset_supported,
        native_min_value=0,
        native_max_value=0xFF,
        native_step=1,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        entity_category=EntityCategory.CONFIG,
    ),
    NumberSpec[CPL03LB](
        key="timeout_alarm_seconds",
        name="Timeout alarm duration",
        translation_key="timeout_alarm_seconds",
        command=_set_timeout,
        value=lambda d: d.timeout_alarm_seconds,
        supported=lambda d: (
            d.work_mode == "cpl01" and d.timeout_alarm_monitored_open is not None
        ),
        native_min_value=0,
        native_max_value=0xFFFF,
        native_step=1,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        entity_category=EntityCategory.CONFIG,
    ),
    NumberSpec[CPL03LB](
        key="timeout_alarm_repeat_interval",
        name="Timeout alarm repeat interval",
        translation_key="timeout_alarm_repeat_interval",
        command=lambda d, v: d.async_set_timeout_alarm_repeat_interval(v),
        value=lambda d: d.timeout_alarm_repeat_interval_minutes,
        supported=lambda d: d.work_mode == "cpl01",
        native_min_value=0,
        native_max_value=0xFF,
        native_step=1,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        entity_category=EntityCategory.CONFIG,
    ),
    NumberSpec[CPL03LB](
        key="set_calculate_flag",
        name="Calculation flag",
        translation_key="set_calculate_flag",
        command=lambda d, v: d.async_set_calculate_flag(v),
        value=lambda d: d.calculate_flag,
        supported=lambda d: d.work_mode == "cpl03",
        native_min_value=0,
        native_max_value=7,
        native_step=1,
        entity_category=EntityCategory.CONFIG,
    ),
    NumberSpec[CPL03LB](
        key="set_pa8_count",
        name="PA8 or single contact counter value",
        translation_key="set_pa8_count",
        command=lambda d, v: d.async_set_count(1, v),
        value=lambda d: d.pulse_count if d.work_mode == "cpl01" else d.pa8_count,
        supported=lambda d: d.work_mode in ("cpl01", "cpl03"),
        native_min_value=0,
        native_max_value=0xFFFFFF,
        native_step=1,
        entity_category=EntityCategory.CONFIG,
    ),
    NumberSpec[CPL03LB](
        key="set_pa4_count",
        name="PA4 counter value",
        translation_key="set_pa4_count",
        command=lambda d, v: d.async_set_count(2, v),
        value=lambda d: d.pa4_count,
        supported=lambda d: d.work_mode == "cpl03",
        native_min_value=0,
        native_max_value=0xFFFFFF,
        native_step=1,
        entity_category=EntityCategory.CONFIG,
    ),
    NumberSpec[CPL03LB](
        key="set_pb15_count",
        name="PB15 counter value",
        translation_key="set_pb15_count",
        command=lambda d, v: d.async_set_count(3, v),
        value=lambda d: d.pb15_count,
        supported=lambda d: d.work_mode == "cpl03",
        native_min_value=0,
        native_max_value=0xFFFFFF,
        native_step=1,
        entity_category=EntityCategory.CONFIG,
    ),
    SwitchSpec[CPL03LB](
        key="event_reporting",
        name="Event reporting",
        translation_key="event_reporting",
        command=lambda d, v: d.async_set_event_reporting(v),
        value=lambda d: (
            None
            if d.event_reporting_disabled is None
            else not d.event_reporting_disabled
        ),
        supported=lambda d: d.work_mode == "cpl01",
        entity_category=EntityCategory.CONFIG,
    ),
    BinarySpec[CPL03LB](
        key="timeout_alarm_monitored_open",
        name="Timeout monitors open contact",
        translation_key="timeout_alarm_monitored_open",
        value=lambda d: d.timeout_alarm_monitored_open,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    SwitchSpec[CPL03LB](
        key="cumulative_counting",
        name="Cumulative counting",
        translation_key="cumulative_counting",
        command=lambda d, v: d.async_set_count_mode(v),
        value=lambda d: d.counts_are_cumulative,
        supported=lambda d: d.work_mode in ("cpl01", "cpl03"),
        entity_category=EntityCategory.CONFIG,
    ),
    SwitchSpec[CPL03LB](
        key="time_sync",
        name="Time synchronization",
        translation_key="time_sync",
        command=lambda d, v: d.async_set_time_sync(v),
        entity_category=EntityCategory.CONFIG,
    ),
    SelectSpec[CPL03LB](
        key="input_mode",
        name="Input mode",
        translation_key="input_mode",
        options=("cpl01", "cpl03"),
        command=lambda d, v: d.async_set_work_mode({"cpl01": 1, "cpl03": 2}[v]),
        value=lambda d: d.work_mode if d.work_mode in ("cpl01", "cpl03") else None,
        entity_category=EntityCategory.CONFIG,
    ),
    ButtonSpec[CPL03LB](
        key="request_configuration",
        name="Request configuration",
        translation_key="request_configuration",
        command=lambda d: d.async_request_configuration(),
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    ButtonSpec[CPL03LB](
        key="clear_counts",
        name="Clear all counters",
        translation_key="clear_counts",
        command=lambda d: d.async_clear_counts(),
        supported=lambda d: d.work_mode in ("cpl01", "cpl03"),
        entity_category=EntityCategory.CONFIG,
    ),
)
