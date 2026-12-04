"""Dragino binary sensors."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING, override

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.components.lorawan import LoRaWANEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from dragino_lorawan import CPL03LB, LDDS75, LDS02, LHT52, LWL02, DraginoDevice

from . import DraginoConfigEntry
from .catalog import async_setup_catalog
from .coordinator import DraginoCoordinator
from .entity import DraginoEntity, async_setup_entities

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DraginoConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up Dragino binary sensors."""
    async_setup_catalog(entry, async_add_entities, "binary_sensor")
    async_setup_entities(
        hass,
        entry,
        async_add_entities,
        lambda coordinator: [
            DraginoDigitalInput(coordinator, channel) for channel in (1, 2)
        ],
    )

    @callback
    def added(coordinator: DraginoCoordinator) -> None:
        if isinstance(coordinator.data, (LDS02, LWL02)):
            async_add_entities(
                [
                    ContactSensor(
                        coordinator,
                        BinarySensorEntityDescription(
                            key="contact"
                            if isinstance(coordinator.data, LDS02)
                            else "moisture",
                            translation_key=(
                                "door"
                                if isinstance(coordinator.data, LDS02)
                                else "moisture"
                            ),
                            device_class=(
                                BinarySensorDeviceClass.DOOR
                                if isinstance(coordinator.data, LDS02)
                                else BinarySensorDeviceClass.MOISTURE
                            ),
                        ),
                    )
                ]
            )

        if isinstance(coordinator.data, LDS02):
            async_add_entities(
                [
                    ContactSensor(
                        coordinator,
                        BinarySensorEntityDescription(
                            key="alarm",
                            translation_key="door_open_alarm",
                            device_class=BinarySensorDeviceClass.PROBLEM,
                        ),
                    )
                ]
            )
            async_add_entities(
                [
                    ContactSensor(
                        coordinator,
                        BinarySensorEntityDescription(
                            key="moisture",
                            translation_key="moisture",
                            device_class=BinarySensorDeviceClass.MOISTURE,
                        ),
                    )
                ]
            )
        elif isinstance(coordinator.data, LWL02):
            async_add_entities(
                [
                    ContactSensor(
                        coordinator,
                        BinarySensorEntityDescription(
                            key="contact",
                            translation_key="door",
                            device_class=BinarySensorDeviceClass.DOOR,
                        ),
                    ),
                    ContactSensor(
                        coordinator,
                        BinarySensorEntityDescription(
                            key="alarm",
                            translation_key="contact_alarm",
                            device_class=BinarySensorDeviceClass.PROBLEM,
                        ),
                    ),
                ]
            )
        elif isinstance(coordinator.data, CPL03LB):
            async_add_entities(
                CPL03LBBinarySensor(coordinator, description)
                for description in CPL03LB_BINARY_SENSORS
            )
        elif isinstance(coordinator.data, LDDS75):
            async_add_entities(
                ModelBinarySensor(coordinator, description)
                for description in LDDS75_BINARY_SENSORS
            )
        elif isinstance(coordinator.data, LHT52):
            async_add_entities(
                ModelBinarySensor(coordinator, description)
                for description in LHT52_BINARY_SENSORS
            )

    entry.async_on_unload(entry.runtime_data.subscribe_coordinator_added(added))


class DraginoDigitalInput(DraginoEntity, BinarySensorEntity):
    """Read a digital input level; only mode 1 reports levels."""

    def __init__(self, coordinator: DraginoCoordinator, channel: int) -> None:
        """Bind a digital input channel."""
        super().__init__(
            coordinator,
            BinarySensorEntityDescription(key="digital_input"),
            channel,
            (1,),
        )

    @property
    @override
    def is_on(self) -> bool | None:
        return self.device.digital_inputs[self.channel]


# Readings each work mode does not supply are unavailable once a mode is observed.
CONTACT_BINARY_MODES: dict[tuple[type, str], tuple[str, ...]] = {
    (LDS02, "moisture"): ("combined",),
    (LWL02, "contact"): ("combined",),
}


class ContactSensor(LoRaWANEntity[DraginoDevice], BinarySensorEntity):
    """Represent a door opening or water leak."""

    coordinator: DraginoCoordinator

    @property
    @override
    def device_info(self) -> DeviceInfo:
        return self.coordinator.device_info

    @property
    @override
    def available(self) -> bool:
        device = self.device
        if TYPE_CHECKING:
            assert isinstance(device, (LDS02, LWL02))
        modes = CONTACT_BINARY_MODES.get((type(device), self.entity_description.key))
        return super().available and (
            modes is None or device.work_mode is None or device.work_mode in modes
        )

    @property
    @override
    def is_on(self) -> bool | None:
        device = self.device
        if TYPE_CHECKING:
            assert isinstance(device, (LDS02, LWL02))
        key = self.entity_description.key
        if key == "alarm":
            return device.alarm
        if key == "moisture" and isinstance(device, LDS02):
            return device.water_leak
        if key == "contact" and isinstance(device, LWL02):
            return device.door_open
        return device.active


@dataclass(frozen=True, kw_only=True)
class CPL03LBBinarySensorDescription(BinarySensorEntityDescription):
    """Describe a dry-contact level or alarm."""

    value_fn: Callable[[CPL03LB], bool | None]
    modes: tuple[str, ...]


CPL03LB_BINARY_SENSORS = (
    CPL03LBBinarySensorDescription(
        key="contact_open",
        translation_key="contact_open",
        device_class=BinarySensorDeviceClass.OPENING,
        value_fn=lambda device: device.contact_open,
        modes=("cpl01",),
    ),
    CPL03LBBinarySensorDescription(
        key="alarm",
        translation_key="contact_alarm",
        device_class=BinarySensorDeviceClass.PROBLEM,
        value_fn=lambda device: device.alarm,
        modes=("cpl01",),
    ),
    *(
        CPL03LBBinarySensorDescription(
            key=key,
            translation_key=key,
            device_class=BinarySensorDeviceClass.OPENING,
            value_fn=value_fn,
            modes=("interrupt",),
        )
        for key, value_fn in (
            ("pa8_open", lambda device: device.pa8_open),
            ("pa4_open", lambda device: device.pa4_open),
            ("pb15_open", lambda device: device.pb15_open),
        )
    ),
)


class CPL03LBBinarySensor(LoRaWANEntity[CPL03LB], BinarySensorEntity):
    """Represent a CPL03-LB contact or alarm without inventing initial levels."""

    coordinator: DraginoCoordinator
    entity_description: CPL03LBBinarySensorDescription

    @property
    @override
    def device_info(self) -> DeviceInfo:
        return self.coordinator.device_info

    @property
    @override
    def available(self) -> bool:
        mode = self.device.work_mode
        return super().available and (
            mode is None or mode in self.entity_description.modes
        )

    @property
    @override
    def is_on(self) -> bool | None:
        return self.entity_description.value_fn(self.device)


@dataclass(frozen=True, kw_only=True)
class ModelBinarySensorDescription[DeviceT: DraginoDevice](
    BinarySensorEntityDescription
):
    """Describe a state supplied by one model."""

    value_fn: Callable[[DeviceT], bool | None]
    supported_fn: Callable[[DeviceT], bool] | None = None


class ModelBinarySensor[DeviceT: DraginoDevice](
    LoRaWANEntity[DeviceT], BinarySensorEntity
):
    """Represent a model-specific state."""

    coordinator: DraginoCoordinator
    entity_description: ModelBinarySensorDescription[DeviceT]

    @property
    @override
    def device_info(self) -> DeviceInfo:
        return self.coordinator.device_info

    @property
    @override
    def available(self) -> bool:
        supported = self.entity_description.supported_fn
        return super().available and (supported is None or supported(self.device))

    @property
    @override
    def is_on(self) -> bool | None:
        return self.entity_description.value_fn(self.device)


LDDS75_BINARY_SENSORS: tuple[ModelBinarySensorDescription[LDDS75], ...] = (
    ModelBinarySensorDescription(
        key="ultrasonic_probe",
        translation_key="ultrasonic_probe",
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda device: device.sensor_detected,
    ),
)

LHT52_BINARY_SENSORS: tuple[ModelBinarySensorDescription[LHT52], ...] = (
    ModelBinarySensorDescription(
        key="external_probe",
        translation_key="external_probe",
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda device: (
            None
            if device.external_sensor_disconnected is None
            else not device.external_sensor_disconnected
        ),
    ),
)
