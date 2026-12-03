"""
Skola24 parent account for Home Assistant.

A device per child. The message entity writes the day's note.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME, Platform

from .auth import Credentials
from .const import DEFAULT_HOST
from .coordinator import Skola24DataUpdateCoordinator, build_client
from .data import Skola24Data

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .data import Skola24ConfigEntry

PLATFORMS: list[Platform] = [
    Platform.SENSOR,
    Platform.BUTTON,
    Platform.TEXT,
]


async def async_setup_entry(hass: HomeAssistant, entry: Skola24ConfigEntry) -> bool:
    """Set up Skola24 from a config entry."""
    session = Path(hass.config.path(f".storage/skola24_{entry.entry_id}_cookies.json"))
    client = build_client(
        hass,
        Credentials(
            username=entry.data[CONF_USERNAME],
            password=entry.data[CONF_PASSWORD],
            host=entry.data.get(CONF_HOST, DEFAULT_HOST),
        ),
        session,
    )
    coordinator = Skola24DataUpdateCoordinator(hass, entry, client)
    entry.runtime_data = Skola24Data(client=client, coordinator=coordinator)

    try:
        await coordinator.async_config_entry_first_refresh()
    except Exception:
        await client.aclose()
        raise
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: Skola24ConfigEntry) -> bool:
    """Unload a config entry and close its HTTP client."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        await entry.runtime_data.client.aclose()
    return unload_ok
