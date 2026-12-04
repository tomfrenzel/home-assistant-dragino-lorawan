"""LDDS75 capabilities and write-only application configuration."""

from homeassistant.const import EntityCategory, UnitOfTime

from dragino_lorawan import LDDS75

from ..model_entities import BinarySpec, NumberSpec

DEVICE_TYPE = LDDS75
SPECS: tuple[BinarySpec[LDDS75] | NumberSpec[LDDS75], ...] = (
    BinarySpec(
        key="supports_extended_payload",
        translation_key="supports_extended_payload",
        name="Supports extended payload",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value=lambda device: device.supports_extended_payload,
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
)
