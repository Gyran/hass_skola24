"""Setup, unload, entities, error mapping and diagnostics."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from homeassistant.config_entries import SOURCE_REAUTH, ConfigEntryState
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from custom_components.skola24.api import (
    Skola24ApiClientAuthenticationError,
    Skola24ApiClientCommunicationError,
    Skola24ApiClientError,
)
from custom_components.skola24.const import DOMAIN
from custom_components.skola24.diagnostics import (
    async_get_config_entry_diagnostics,
)

from .conftest import GUID, USERNAME

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant


async def _setup(hass: HomeAssistant, entry) -> None:
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


def _state(hass: HomeAssistant, platform: str, key: str):
    entity_id = er.async_get(hass).async_get_entity_id(
        platform, DOMAIN, f"{GUID}_{key}"
    )
    return hass.states.get(entity_id)


async def test_setup_creates_entities(
    hass: HomeAssistant, mock_api, mock_entry
) -> None:
    await _setup(hass, mock_entry)
    assert mock_entry.state is ConfigEntryState.LOADED
    assert DOMAIN not in hass.data
    ids = {
        e.unique_id
        for e in er.async_entries_for_config_entry(
            er.async_get(hass), mock_entry.entry_id
        )
    }
    assert ids == {
        f"{GUID}_ordinary_times",
        f"{GUID}_exception_times",
        f"{GUID}_current_lesson",
        f"{GUID}_next_lesson",
        f"{GUID}_message",
        f"{GUID}_update_data",
    }
    assert _state(hass, "sensor", "ordinary_times").state == "07:30-16:30"
    assert _state(hass, "sensor", "exception_times").state == "08:00-15:00"
    assert _state(hass, "sensor", "current_lesson").state == "SV"
    assert _state(hass, "text", "message").state == "Hämtas av mormor"
    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, GUID), mock_entry.entry_id
    )
    assert device.name == "Alva Andersson"
    assert device.manufacturer == "Skola24"
    assert device.model == "Förskola A"


async def test_unload_closes_client(hass: HomeAssistant, mock_api, mock_entry) -> None:
    await _setup(hass, mock_entry)
    client = mock_entry.runtime_data.client
    assert await hass.config_entries.async_unload(mock_entry.entry_id)
    await hass.async_block_till_done()
    assert mock_entry.state is ConfigEntryState.NOT_LOADED
    assert client._http.is_closed


async def test_auth_error_starts_reauth(
    hass: HomeAssistant, mock_api, mock_entry
) -> None:
    mock_api["overview"].side_effect = Skola24ApiClientAuthenticationError("bad")
    mock_entry.add_to_hass(hass)
    assert not await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()
    assert mock_entry.state is ConfigEntryState.SETUP_ERROR
    flows = hass.config_entries.flow.async_progress_by_handler(DOMAIN)
    assert [flow["context"]["source"] for flow in flows] == [SOURCE_REAUTH]


async def test_api_error_retries_setup(
    hass: HomeAssistant, mock_api, mock_entry
) -> None:
    mock_api["overview"].side_effect = Skola24ApiClientCommunicationError("down")
    mock_entry.add_to_hass(hass)
    assert not await hass.config_entries.async_setup(mock_entry.entry_id)
    assert mock_entry.state is ConfigEntryState.SETUP_RETRY


async def test_last_data_stays_after_failed_refresh(
    hass: HomeAssistant, mock_api, mock_entry
) -> None:
    await _setup(hass, mock_entry)
    mock_api["overview"].side_effect = Skola24ApiClientError("odd answer")
    coordinator = mock_entry.runtime_data.coordinator
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert not coordinator.last_update_success
    assert _state(hass, "sensor", "ordinary_times").state == "07:30-16:30"


async def test_timetable_failure_keeps_the_rest(
    hass: HomeAssistant, mock_api, mock_entry
) -> None:
    mock_api["timetable"].side_effect = KeyError("lessonInfo")
    await _setup(hass, mock_entry)
    assert _state(hass, "sensor", "current_lesson").state == ""
    assert _state(hass, "text", "message").state == "Hämtas av mormor"


async def test_message_is_written(hass: HomeAssistant, mock_api, mock_entry) -> None:
    await _setup(hass, mock_entry)
    entity_id = _state(hass, "text", "message").entity_id
    await hass.services.async_call(
        "text", "set_value", {"entity_id": entity_id, "value": "Sjuk"}, blocking=True
    )
    client = mock_entry.runtime_data.client
    mock_api["save"].assert_awaited_once_with(client, GUID, "Sjuk")

    mock_api["save"].side_effect = Skola24ApiClientError("not saved")
    with pytest.raises(HomeAssistantError, match="not saved"):
        await hass.services.async_call(
            "text",
            "set_value",
            {"entity_id": entity_id, "value": "Sjuk"},
            blocking=True,
        )


async def test_diagnostics_redacts(hass: HomeAssistant, mock_api, mock_entry) -> None:
    await _setup(hass, mock_entry)
    diag = await async_get_config_entry_diagnostics(hass, mock_entry)
    dumped = str(diag)
    for secret in ("password123", USERNAME, GUID, "Alva", "Förskola", "mormor", "Sal"):
        assert secret not in dumped
    assert diag["children"][0]["ordinary_times"] == [{"start": "07:30", "end": "16:30"}]
    assert diag["children"][0]["lessons"][0]["title"] == "SV"
