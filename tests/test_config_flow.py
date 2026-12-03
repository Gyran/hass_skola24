"""Config and reauth flow tests."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME
from homeassistant.data_entry_flow import FlowResultType

from custom_components.skola24.api import (
    Skola24ApiClientAuthenticationError,
    Skola24ApiClientCommunicationError,
    Skola24ApiClientError,
    Skola24ApiClientNoChildrenError,
)
from custom_components.skola24.const import DOMAIN

from .conftest import HOST, USERNAME

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

USER = {
    CONF_USERNAME: f" {USERNAME} ",
    CONF_PASSWORD: "password123",
    CONF_HOST: HOST,
}


async def _submit(hass: HomeAssistant, user_input: dict[str, str]):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    return await hass.config_entries.flow.async_configure(result["flow_id"], user_input)


async def test_user_flow_creates_entry(hass: HomeAssistant, mock_api) -> None:
    result = await _submit(hass, USER)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == USERNAME
    assert result["data"] == {**USER, CONF_USERNAME: USERNAME}
    assert result["result"].unique_id == f"{USERNAME}@{HOST}"


@pytest.mark.parametrize(
    ("raised", "error"),
    [
        (Skola24ApiClientAuthenticationError("bad"), "auth"),
        (Skola24ApiClientCommunicationError("down"), "connection"),
        (Skola24ApiClientError("odd answer"), "connection"),
        (Skola24ApiClientNoChildrenError("nobody"), "no_devices"),
        (KeyError("surprise"), "unknown"),
    ],
)
async def test_user_flow_errors(
    hass: HomeAssistant, mock_api, raised: Exception, error: str
) -> None:
    mock_api["children"].side_effect = raised
    result = await _submit(hass, USER)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": error}


async def test_user_flow_no_children(hass: HomeAssistant, mock_api) -> None:
    mock_api["children"].return_value = []
    result = await _submit(hass, USER)
    assert result["errors"] == {"base": "no_devices"}


async def test_user_flow_aborts_on_same_account(
    hass: HomeAssistant, mock_api, mock_entry
) -> None:
    mock_entry.add_to_hass(hass)
    result = await _submit(hass, {**USER, CONF_USERNAME: USERNAME.upper()})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_reauth_updates_and_reloads(
    hass: HomeAssistant, mock_api, mock_entry
) -> None:
    mock_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()
    result = await mock_entry.start_reauth_flow(hass)
    assert result["step_id"] == "reauth_confirm"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_PASSWORD: "newpassword1"}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert mock_entry.data[CONF_PASSWORD] == "newpassword1"
    assert mock_entry.data[CONF_USERNAME] == USERNAME


async def test_reauth_wrong_password(hass: HomeAssistant, mock_api, mock_entry) -> None:
    mock_entry.add_to_hass(hass)
    mock_api["children"].side_effect = Skola24ApiClientAuthenticationError("bad")
    result = await mock_entry.start_reauth_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_PASSWORD: "stillwrong"}
    )
    assert result["errors"] == {"base": "auth"}
    assert mock_entry.data[CONF_PASSWORD] == "password123"
