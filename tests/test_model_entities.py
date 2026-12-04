"""Shared control semantics independent of a particular command opcode."""

from asyncio import CancelledError, Event, timeout
from unittest.mock import AsyncMock, patch

from dragino_lorawan import LHT65
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from lorawan_connection import ConnectionUnavailable, DeviceDescriptor, DownlinkError
import pytest

from custom_components.dragino_lorawan.coordinator import DraginoCoordinator
from custom_components.dragino_lorawan.model_entities import (
    ConfigurationNumber,
    NumberSpec,
)


@pytest.fixture
def control(hass: HomeAssistant, descriptor: DeviceDescriptor) -> ConfigurationNumber:
    """Build a readback-capable control using a deliberately independent getter."""
    device = LHT65(descriptor)
    return ConfigurationNumber(
        DraginoCoordinator(hass, device),
        NumberSpec(
            key="test",
            name="Test",
            native_min_value=0,
            native_max_value=255,
            command=AsyncMock(),
            value=lambda device: device.external_count,
        ),
    )


async def test_request_is_not_readback(control: ConfigurationNumber) -> None:
    """Queueing only records local intent, even if old readback is present."""
    control.device.values["external_count"] = 4
    with patch.object(control, "async_write_ha_state"):
        await control.async_set_native_value(12)
    assert control.native_value == 4
    assert control.extra_state_attributes == {
        "last_requested": 12,
        "readback": "reported",
        "request_is_confirmation": False,
    }
    assert control.extra_restore_state_data.as_dict() == {"requested": 12}


@pytest.mark.parametrize("value", [True, 1.5, float("inf"), float("nan"), -1, 256])
async def test_number_validation(control: ConfigurationNumber, value: float) -> None:
    """Reject unencodable values without submitting a coroutine."""
    with pytest.raises(ServiceValidationError):
        await control.async_set_native_value(value)
    control.entity_description.command.assert_not_awaited()


@pytest.mark.parametrize(
    ("error", "exception"),
    [
        (ConnectionUnavailable("offline"), HomeAssistantError),
        (DownlinkError("denied"), HomeAssistantError),
        (ValueError("invalid"), ServiceValidationError),
        (TypeError("type"), ServiceValidationError),
        (RuntimeError("firmware unknown"), ServiceValidationError),
        (TimeoutError(), HomeAssistantError),
        (CancelledError(), CancelledError),
    ],
)
async def test_request_failure(
    control: ConfigurationNumber, error: BaseException, exception: type[BaseException]
) -> None:
    """Failed or cancelled commands cannot update requested or reported state."""
    control.entity_description.command.side_effect = error
    with pytest.raises(exception):
        await control.async_set_native_value(12)
    assert control.native_value is None
    assert control.extra_state_attributes["last_requested"] is None


async def test_enqueue_deadline(control: ConfigurationNumber) -> None:
    """Bound enqueue waits without swallowing cancellation."""

    async def stalled(*_args: object) -> None:
        await Event().wait()

    control.entity_description.command.side_effect = stalled
    with (
        patch(
            "custom_components.dragino_lorawan.model_entities.timeout",
            return_value=timeout(0),
        ),
        pytest.raises(HomeAssistantError) as error,
    ):
        await control.async_set_native_value(12)
    assert error.value.translation_key == "command_queue_timeout"
    assert control.extra_state_attributes["last_requested"] is None
