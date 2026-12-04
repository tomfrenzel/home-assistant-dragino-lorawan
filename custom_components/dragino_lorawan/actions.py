"""Multi-value device actions for commands that must be set atomically."""

from asyncio import timeout
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from typing import Any

from homeassistant.components.lorawan import DeviceManager, device_identifier
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import device_registry as dr
from lorawan_connection import ConnectionUnavailable, DownlinkError
import voluptuous as vol

from dragino_lorawan import CPL03LB, LT22222L, DraginoDevice

from .const import DOMAIN
from .coordinator import DraginoCoordinator


def _integer(minimum: int, maximum: int) -> Callable[[object], int]:
    """Validate a strict integer service field, rejecting booleans."""

    def validate(value: object) -> int:
        if isinstance(value, bool) or not isinstance(value, int):
            raise vol.Invalid("Value must be an integer")
        if not minimum <= value <= maximum:
            raise vol.Invalid(f"Value must be between {minimum} and {maximum}")
        return value

    return validate


def _boolean(value: object) -> bool:
    """Validate a strict boolean service field."""
    if not isinstance(value, bool):
        raise vol.Invalid("Value must be a boolean")
    return value


def _input_edge(value: object) -> int:
    """Translate the action selector's named edge into the library enum."""
    if isinstance(value, str):
        try:
            return {"falling": 0, "rising": 1, "both": 2}[value]
        except KeyError as err:
            raise vol.Invalid("Edge must be falling, rising, or both") from err
    return _integer(0, 2)(value)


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


@dataclass(frozen=True)
class DeviceAction[T: DraginoDevice]:
    """A device-targeted action with an explicit, typed command."""

    name: str
    device_type: type[T]
    schema: vol.Schema
    command: Callable[[T, Mapping[str, Any]], Awaitable[None]]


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
    action: DeviceAction[T],
) -> None:
    """Run a validated action with the same bounded queue/error behavior as entities."""
    device = _device_for_action(
        hass, manager, config_entry_id, call.data["device_id"], action.device_type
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


_DEVICE_ID = vol.Required("device_id")

_CPL03LB_ACTIONS = (
    DeviceAction(
        name="cpl03lb_set_mod2_trigger",
        device_type=CPL03LB,
        schema=vol.Schema(
            {
                _DEVICE_ID: _device_id,
                vol.Required("channel"): vol.All(_integer(1, 3), vol.In((1, 2, 3))),
                vol.Required("rising"): _boolean,
                vol.Required("delay_milliseconds"): _integer(0, 0xFFFF),
            }
        ),
        command=lambda device, data: device.async_set_mod2_trigger(
            data["channel"], data["rising"], data["delay_milliseconds"]
        ),
    ),
    DeviceAction(
        name="cpl03lb_set_report_on_change",
        device_type=CPL03LB,
        schema=vol.Schema(
            {
                _DEVICE_ID: _device_id,
                vol.Required("enabled"): _boolean,
                vol.Required("pa8_threshold"): _integer(0, 0xFFFF),
                vol.Required("pa4_threshold"): _integer(0, 0xFFFF),
                vol.Required("pb15_threshold"): _integer(0, 0xFFFF),
            }
        ),
        command=lambda device, data: device.async_set_report_on_change(
            data["enabled"],
            data["pa8_threshold"],
            data["pa4_threshold"],
            data["pb15_threshold"],
        ),
    ),
)

_LT22222L_ACTIONS = (
    DeviceAction(
        name="lt22222l_set_input_trigger",
        device_type=LT22222L,
        schema=vol.Schema(
            {
                _DEVICE_ID: _device_id,
                vol.Required("channel"): vol.All(_integer(1, 2), vol.In((1, 2))),
                vol.Required("edge"): _input_edge,
                vol.Required("duration_milliseconds"): _integer(0, 0xFFFF),
            }
        ),
        command=lambda device, data: device.async_set_input_trigger(
            data["channel"], data["edge"], data["duration_milliseconds"]
        ),
    ),
    DeviceAction(
        name="lt22222l_set_analog_trigger_limits",
        device_type=LT22222L,
        schema=vol.Schema(
            {
                _DEVICE_ID: _device_id,
                vol.Required("current"): _boolean,
                vol.Required("low1"): _integer(0, 0xFFFF),
                vol.Required("high1"): _integer(0, 0xFFFF),
                vol.Required("low2"): _integer(0, 0xFFFF),
                vol.Required("high2"): _integer(0, 0xFFFF),
            }
        ),
        command=lambda device, data: device.async_set_analog_trigger_limits(
            data["current"],
            data["low1"],
            data["high1"],
            data["low2"],
            data["high2"],
        ),
    ),
    DeviceAction(
        name="lt22222l_set_digital_output_timed",
        device_type=LT22222L,
        schema=vol.Schema(
            {
                _DEVICE_ID: _device_id,
                vol.Required("channel"): vol.All(_integer(1, 2), vol.In((1, 2))),
                vol.Required("on"): _boolean,
                vol.Required("revert"): _boolean,
                vol.Required("milliseconds"): _integer(0, 0xFFFFFFFF),
            }
        ),
        command=lambda device, data: device.async_set_digital_output_timed(
            data["channel"], data["on"], data["revert"], data["milliseconds"]
        ),
    ),
    DeviceAction(
        name="lt22222l_set_relays_timed",
        device_type=LT22222L,
        schema=vol.Schema(
            {
                _DEVICE_ID: _device_id,
                vol.Required("relay1"): _boolean,
                vol.Required("relay2"): _boolean,
                vol.Required("revert"): _boolean,
                vol.Required("milliseconds"): _integer(0, 0xFFFFFFFF),
            }
        ),
        command=lambda device, data: device.async_set_relays_timed(
            data["relay1"], data["relay2"], data["revert"], data["milliseconds"]
        ),
    ),
)


def async_register_actions(
    hass: HomeAssistant,
    manager: DeviceManager[DraginoDevice, DraginoCoordinator],
    config_entry_id: str,
) -> Callable[[], None]:
    """Register model-specific actions and return their unload callback."""
    actions = (*_CPL03LB_ACTIONS, *_LT22222L_ACTIONS)
    for action in actions:

        async def handle(
            call: ServiceCall, *, registered_action: DeviceAction[Any] = action
        ) -> None:
            await _async_run_action(
                hass, manager, config_entry_id, call, registered_action
            )

        hass.services.async_register(DOMAIN, action.name, handle, schema=action.schema)

    def unregister() -> None:
        for action in actions:
            hass.services.async_remove(DOMAIN, action.name)

    return unregister
