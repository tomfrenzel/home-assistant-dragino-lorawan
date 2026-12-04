"""Dragino entities."""

from collections.abc import Callable
from dataclasses import replace
from typing import TYPE_CHECKING, override

from homeassistant.components.lorawan import LoRaWANEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import EntityDescription
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from dragino_lorawan import LT22222L, DraginoDevice

from . import DraginoConfigEntry
from .coordinator import DraginoCoordinator


@callback
def async_setup_entities(
    hass: HomeAssistant,
    entry: DraginoConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
    factory: Callable[[DraginoCoordinator], list[DraginoEntity]],
) -> None:
    """Add entities for existing and future models."""

    @callback
    def added(coordinator: DraginoCoordinator) -> None:
        if isinstance(coordinator.data, LT22222L):
            async_add_entities(factory(coordinator))

    entry.async_on_unload(entry.runtime_data.subscribe_coordinator_added(added))


class DraginoEntity(LoRaWANEntity[DraginoDevice]):
    """Represent an LT-22222-L channel."""

    coordinator: DraginoCoordinator

    def __init__(
        self,
        coordinator: DraginoCoordinator,
        description: EntityDescription,
        channel: int,
        modes: tuple[int, ...] | None = None,
    ) -> None:
        """Initialize a channel entity, optionally limited to work modes."""
        super().__init__(
            coordinator,
            replace(
                description,
                key=f"{description.key}_{channel}",
                translation_key=description.key,
                translation_placeholders={"channel": str(channel)},
            ),
        )
        self.channel = channel
        self._modes = modes

    @property
    @override
    def available(self) -> bool:
        # Readings the observed work mode does not supply are unavailable.
        mode = self.device.mode
        return super().available and (
            self._modes is None or mode is None or mode in self._modes
        )

    @property
    @override
    def device_info(self) -> DeviceInfo:
        return self.coordinator.device_info

    @property
    @override
    def device(self) -> LT22222L:
        """Return the LT-22222-L device."""
        device = self.coordinator.data
        if TYPE_CHECKING:
            assert isinstance(device, LT22222L)
        return device
