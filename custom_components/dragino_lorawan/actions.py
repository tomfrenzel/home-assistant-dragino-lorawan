"""Register the device actions defined by the model catalogs."""

from asyncio import timeout
from collections.abc import Callable
from typing import Any

from homeassistant.components.lorawan import DeviceManager, device_identifier
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import device_registry as dr
from lorawan_connection import ConnectionUnavailable, DownlinkError
import voluptuous as vol

from dragino_lorawan import LT22222L, DraginoDevice

from .const import DOMAIN
from .coordinator import DraginoCoordinator
from .model_entities import ActionSpec, strict_boolean, strict_integer
from .models import CATALOGS


def _device_id(value: object) -> str:
    """Require one device from the Home Assistant action target."""
    if isinstance(value, str):
        return value
    if (
        isinstance(value, (list, tuple))
        and len(value) == 1
        and isinstance(value[0], str)
    ):
        return value[0]
    raise vol.Invalid("Select exactly one Dragino device")


def _device_for_action[T: DraginoDevice](
    hass: HomeAssistant,
    manager: DeviceManager[DraginoDevice, DraginoCoordinator],
    config_entry_id: str,
    device_id: str,
    device_type: type[T],
) -> T:
    """Resolve one registered Dragino device and enforce its model."""
    registry = dr.async_get(hass)
    for coordinator in manager.coordinators.values():
        device = coordinator.data
        entry = registry.async_get_device_by_identifier(
            device_identifier(DOMAIN, device), config_entry_id
        )
        if entry is None or entry.id != device_id:
            continue
        if not isinstance(device, device_type):
            raise ServiceValidationError(
                f"This action requires a {device_type.model_name} device"
            )
        return device
    raise ServiceValidationError("The Dragino device is not currently available")


async def _async_run_action[T: DraginoDevice](
    hass: HomeAssistant,
    manager: DeviceManager[DraginoDevice, DraginoCoordinator],
    config_entry_id: str,
    call: ServiceCall,
    device_type: type[T],
    action: ActionSpec[T],
) -> None:
    """Run a validated action with the same bounded queue/error behavior as entities."""
    device = _device_for_action(
        hass, manager, config_entry_id, call.data["device_id"], device_type
    )
    try:
        async with timeout(30):
            await action.command(device, call.data)
    except TimeoutError as err:
        raise HomeAssistantError(
            translation_domain=DOMAIN, translation_key="command_queue_timeout"
        ) from err
    except (ConnectionUnavailable, DownlinkError) as err:
        raise HomeAssistantError(
            translation_domain=DOMAIN, translation_key="command_failed"
        ) from err
    except (ValueError, TypeError, RuntimeError) as err:
        raise ServiceValidationError(str(err)) from err


def _input_edge(value: object) -> int:
    """Translate the action selector's named edge into the library enum."""
    if isinstance(value, str):
        try:
            return {"falling": 0, "rising": 1, "both": 2}[value]
        except KeyError as err:
            raise vol.Invalid("Edge must be falling, rising, or both") from err
    return strict_integer(0, 2)(value)


_LT22222L_ACTIONS = (
    ActionSpec[LT22222L](
        name="lt22222l_set_input_trigger",
        schema={
            vol.Required("channel"): vol.All(strict_integer(1, 2), vol.In((1, 2))),
            vol.Required("edge"): _input_edge,
            vol.Required("duration_milliseconds"): strict_integer(0, 0xFFFF),
        },
        command=lambda d, data: d.async_set_input_trigger(
            data["channel"], data["edge"], data["duration_milliseconds"]
        ),
    ),
    ActionSpec[LT22222L](
        name="lt22222l_set_analog_trigger_limits",
        schema={
            vol.Required("current"): strict_boolean,
            vol.Required("low1"): strict_integer(0, 0xFFFF),
            vol.Required("high1"): strict_integer(0, 0xFFFF),
            vol.Required("low2"): strict_integer(0, 0xFFFF),
            vol.Required("high2"): strict_integer(0, 0xFFFF),
        },
        command=lambda d, data: d.async_set_analog_trigger_limits(
            data["current"], data["low1"], data["high1"], data["low2"], data["high2"]
        ),
    ),
    ActionSpec[LT22222L](
        name="lt22222l_set_digital_output_timed",
        schema={
            vol.Required("channel"): vol.All(strict_integer(1, 2), vol.In((1, 2))),
            vol.Required("on"): strict_boolean,
            vol.Required("revert"): strict_boolean,
            vol.Required("milliseconds"): strict_integer(0, 0xFFFFFFFF),
        },
        command=lambda d, data: d.async_set_digital_output_timed(
            data["channel"], data["on"], data["revert"], data["milliseconds"]
        ),
    ),
    ActionSpec[LT22222L](
        name="lt22222l_set_relays_timed",
        schema={
            vol.Required("relay1"): strict_boolean,
            vol.Required("relay2"): strict_boolean,
            vol.Required("revert"): strict_boolean,
            vol.Required("milliseconds"): strict_integer(0, 0xFFFFFFFF),
        },
        command=lambda d, data: d.async_set_relays_timed(
            data["relay1"], data["relay2"], data["revert"], data["milliseconds"]
        ),
    ),
)


def async_register_actions(
    hass: HomeAssistant,
    manager: DeviceManager[DraginoDevice, DraginoCoordinator],
    config_entry_id: str,
) -> Callable[[], None]:
    """Register model-defined actions and return their unload callback."""
    actions = [
        (catalog.DEVICE_TYPE, action)
        for catalog in CATALOGS
        for action in getattr(catalog, "ACTIONS", ())
    ] + [(LT22222L, action) for action in _LT22222L_ACTIONS]
    for device_type, action in actions:

        async def handle(
            call: ServiceCall,
            *,
            device_type: type[DraginoDevice] = device_type,
            action: ActionSpec[Any] = action,
        ) -> None:
            await _async_run_action(
                hass, manager, config_entry_id, call, device_type, action
            )

        hass.services.async_register(
            DOMAIN,
            action.name,
            handle,
            schema=vol.Schema({vol.Required("device_id"): _device_id, **action.schema}),
        )

    def unregister() -> None:
        for _, action in actions:
            hass.services.async_remove(DOMAIN, action.name)

    return unregister
