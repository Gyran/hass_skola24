"""Diagnostics for Skola24."""

from __future__ import annotations

from dataclasses import asdict
from typing import TYPE_CHECKING, Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .data import Skola24ConfigEntry

TO_REDACT_ENTRY = {
    CONF_USERNAME,
    CONF_PASSWORD,
    "unique_id",
    "title",
}
# A child's name, school, note and teachers are nobody else's business.
TO_REDACT_CHILD = {
    "guid",
    "name",
    "school",
    "message",
    "details",
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,
    entry: Skola24ConfigEntry,
) -> dict[str, Any]:
    """Return redacted diagnostics for a config entry."""
    coordinator = entry.runtime_data.coordinator
    return {
        "entry": async_redact_data(entry.as_dict(), TO_REDACT_ENTRY),
        "children": [
            async_redact_data(asdict(day), TO_REDACT_CHILD)
            for day in (coordinator.data or {}).values()
        ],
    }
