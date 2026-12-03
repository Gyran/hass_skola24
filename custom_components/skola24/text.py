"""The day's note. Editing it writes to Skola24. Empty clears it."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.text import TextEntity
from homeassistant.exceptions import HomeAssistantError

from .api import Skola24ApiClientError, set_temporary_change_message
from .entity import Skola24Entity

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from .coordinator import Skola24DataUpdateCoordinator
    from .data import Skola24ConfigEntry

_MAX_STATE = 255


async def async_setup_entry(
    hass: HomeAssistant,
    entry: Skola24ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add a message entity for every child."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities(
        MessageText(coordinator, guid, day.name)
        for guid, day in coordinator.data.items()
    )


class MessageText(Skola24Entity, TextEntity):
    """The day's note for one child."""

    _attr_translation_key = "message"
    _attr_icon = "mdi:message-text"
    _attr_native_min = 0
    _attr_native_max = _MAX_STATE

    def __init__(
        self, coordinator: Skola24DataUpdateCoordinator, guid: str, name: str
    ) -> None:
        """Initialize."""
        super().__init__(coordinator, guid, name)
        self._attr_unique_id = f"{guid}_message"

    @property
    def native_value(self) -> str | None:
        """Return the note, cut to what a state can hold."""
        day = self.day
        return None if day is None else (day.message or "")[:_MAX_STATE]

    @property
    def extra_state_attributes(self) -> dict[str, str | None]:
        """Return the full note. State is capped at 255 characters."""
        day = self.day
        return {"message": day.message if day else None}

    async def async_set_value(self, value: str) -> None:
        """Replace whatever note the day has."""
        try:
            await set_temporary_change_message(
                self.coordinator.client, self._guid, value
            )
        except (Skola24ApiClientError, ValueError) as err:
            raise HomeAssistantError(
                f"Skola24 did not save the message: {err}"
            ) from err
        await self.coordinator.async_request_refresh()
