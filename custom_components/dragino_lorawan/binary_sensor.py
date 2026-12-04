"""Dragino binary sensors."""

from typing import override

from homeassistant.components.binary_sensor import (
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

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
