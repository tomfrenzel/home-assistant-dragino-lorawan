"""Dragino binary sensors."""

from typing import TYPE_CHECKING, override

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.components.lorawan import LoRaWANEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from dragino_lorawan import LWL02, DraginoDevice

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
        if isinstance(coordinator.data, LWL02):
            async_add_entities(
                ContactSensor(coordinator, description)
                for description in (
                    BinarySensorEntityDescription(
                        key="moisture",
                        translation_key="moisture",
                        device_class=BinarySensorDeviceClass.MOISTURE,
                    ),
                    BinarySensorEntityDescription(
                        key="contact",
                        translation_key="door",
                        device_class=BinarySensorDeviceClass.DOOR,
                    ),
                    BinarySensorEntityDescription(
                        key="alarm",
                        translation_key="contact_alarm",
                        device_class=BinarySensorDeviceClass.PROBLEM,
                    ),
                )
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


# Readings the leak work mode does not supply are unavailable once observed.
CONTACT_BINARY_MODES: dict[str, tuple[str, ...]] = {"contact": ("combined",)}


class ContactSensor(LoRaWANEntity[DraginoDevice], BinarySensorEntity):
    """Represent an LWL02 water leak, door contact or alarm."""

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
            assert isinstance(device, LWL02)
        modes = CONTACT_BINARY_MODES.get(self.entity_description.key)
        return super().available and (
            modes is None or device.work_mode is None or device.work_mode in modes
        )

    @property
    @override
    def is_on(self) -> bool | None:
        device = self.device
        if TYPE_CHECKING:
            assert isinstance(device, LWL02)
        key = self.entity_description.key
        if key == "alarm":
            return device.alarm
        if key == "contact":
            return device.door_open
        return device.active
