"""LDS02 measurements and door-mode application controls."""

from homeassistant.const import EntityCategory, UnitOfTime

from dragino_lorawan import LDS02

from ..model_entities import BinarySpec, ButtonSpec, NumberSpec, SensorSpec, SwitchSpec

DEVICE_TYPE = LDS02
SPECS = (
    SensorSpec[LDS02](
        key="work_mode",
        name="Work mode",
        translation_key="work_mode",
        value=lambda d: d.work_mode,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    SensorSpec[LDS02](
        key="edc_count_mode",
        name="EDC count selector",
        translation_key="edc_count_mode",
        value=lambda d: d.edc_count_mode,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    SensorSpec[LDS02](
        key="edc_count",
        name="EDC count",
        translation_key="edc_count",
        value=lambda d: d.edc_count,
    ),
    BinarySpec[LDS02](
        key="supports_edc",
        name="EDC firmware support",
        translation_key="supports_edc",
        value=lambda d: d.supports_edc,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    NumberSpec[LDS02](
        key="reporting_interval",
        name="Reporting interval",
        translation_key="reporting_interval",
        command=lambda d, v: d.async_set_reporting_interval(v),
        native_min_value=1,
        native_max_value=0xFFFFFF,
        native_step=1,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        entity_category=EntityCategory.CONFIG,
    ),
    NumberSpec[LDS02](
        key="open_timeout_alarm",
        name="Open door timeout alarm",
        translation_key="open_timeout_alarm",
        command=lambda d, v: d.async_set_open_timeout_alarm(v),
        supported=lambda d: d.work_mode == "door",
        native_min_value=0,
        native_max_value=0xFFFF,
        native_step=1,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        entity_category=EntityCategory.CONFIG,
    ),
    SwitchSpec[LDS02](
        key="event_reporting",
        name="Event reporting",
        translation_key="event_reporting",
        command=lambda d, v: d.async_set_event_reporting(v),
        supported=lambda d: d.work_mode == "door",
        entity_category=EntityCategory.CONFIG,
    ),
    ButtonSpec[LDS02](
        key="request_reset",
        name="Request reset",
        translation_key="request_reset",
        command=lambda d: d.async_reset_count(),
        supported=lambda d: d.work_mode == "door",
        entity_category=EntityCategory.CONFIG,
    ),
)
