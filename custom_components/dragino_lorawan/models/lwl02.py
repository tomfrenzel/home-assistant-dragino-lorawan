"""LWL02 reported mode and non-optimistic application controls."""

from homeassistant.const import EntityCategory, UnitOfTime

from dragino_lorawan import LWL02

from ..model_entities import ButtonSpec, NumberSpec, SensorSpec, SwitchSpec

DEVICE_TYPE = LWL02
SPECS = (
    SensorSpec[LWL02](
        key="work_mode",
        name="Work mode",
        translation_key="work_mode",
        value=lambda d: d.work_mode,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    NumberSpec[LWL02](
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
    SwitchSpec[LWL02](
        key="event_reporting",
        name="Event reporting",
        translation_key="event_reporting",
        command=lambda d, v: d.async_set_event_reporting(v),
        supported=lambda d: d.work_mode == "leak",
        entity_category=EntityCategory.CONFIG,
    ),
    ButtonSpec[LWL02](
        key="request_reset",
        name="Request reset",
        translation_key="request_reset",
        command=lambda d: d.async_reset_count(),
        entity_category=EntityCategory.CONFIG,
    ),
)
