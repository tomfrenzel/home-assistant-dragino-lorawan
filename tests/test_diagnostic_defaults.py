"""Tests for the default-enabled diagnostic entities."""

from dragino_lorawan import (
    CPL03LB,
    LDDS75,
    LDS02,
    LHT52,
    LHT65,
    LHT65N,
    LSE01,
    LT22222L,
    LWL02,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from lorawan_connection import DeviceDescriptor
from lorawan_connection.mock import MockConnection
import pytest
from pytest_homeassistant.common import MockConfigEntry

ENABLED_DIAGNOSTICS = {
    "battery",
    "work_mode",
    "reported_work_mode",
    "reported_external_sensor_mode",
    "external_sensor_type",
    "firmware_version",
}
# Models whose work mode is the reported external sensor mode or type.
MODE_DIAGNOSTICS = {
    LHT65: "reported_external_sensor_mode",
    LHT65N: "external_sensor_type",
}


@pytest.fixture(
    params=[LT22222L, LHT65, LHT65N, LHT52, LDS02, LWL02, CPL03LB, LDDS75, LSE01]
)
def descriptor(request) -> DeviceDescriptor:
    """Describe each supported model on a stack it is catalogued for."""
    stack = next(iter(request.param.identifiers))
    brand, model = request.param.identifiers[stack]
    return DeviceDescriptor(
        network_id="network",
        dev_eui="0201010101010101",
        name="Garden",
        stack=stack,
        brand_id=brand,
        model_id=model,
        application_id="app",
        profile_id="profile",
    )


@pytest.fixture
def mock_connection(descriptor: DeviceDescriptor) -> MockConnection:
    """Provide a connection on the descriptor's stack."""
    return MockConnection([descriptor], stack_type=descriptor.stack)


@pytest.mark.usefixtures("connection_entry")
async def test_only_essential_diagnostics_enabled(
    hass: HomeAssistant, config_entry: MockConfigEntry, descriptor: DeviceDescriptor
) -> None:
    """Enable only battery, work mode, firmware and buttons among diagnostics."""
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    enabled = {
        entry.unique_id.rsplit(":", 1)[1]
        for entry in er.async_entries_for_config_entry(
            er.async_get(hass), config_entry.entry_id
        )
        if entry.entity_category is er.EntityCategory.DIAGNOSTIC
        and entry.domain != "button"
        and entry.disabled_by is None
    }
    assert enabled <= ENABLED_DIAGNOSTICS
    for model, key in MODE_DIAGNOSTICS.items():
        if model.identifiers.get(descriptor.stack) == (
            descriptor.brand_id,
            descriptor.model_id,
        ):
            assert key in enabled
    await hass.config_entries.async_unload(config_entry.entry_id)
