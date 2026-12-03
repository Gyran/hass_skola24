"""A diagnostic button per child that refreshes the data on demand."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.button import ButtonEntity
from homeassistant.const import EntityCategory

from .entity import Skola24Entity

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from .coordinator import Skola24DataUpdateCoordinator
    from .data import Skola24ConfigEntry


async def async_setup_entry(
    hass: HomeAssistant,
    entry: Skola24ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add an update button for every child."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities(
        UpdateButton(coordinator, guid, day.name)
        for guid, day in coordinator.data.items()
    )


class UpdateButton(Skola24Entity, ButtonEntity):
    """Fetch new data now instead of at the next poll."""

    _attr_translation_key = "update_data"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:refresh"

    def __init__(
        self, coordinator: Skola24DataUpdateCoordinator, guid: str, name: str
    ) -> None:
        """Initialize."""
        super().__init__(coordinator, guid, name)
        self._attr_unique_id = f"{guid}_update_data"

    @property
    def available(self) -> bool:
        """Stay pressable when the data is gone; pressing is how it comes back."""
        return True

    async def async_press(self) -> None:
        """Ask the coordinator for a refresh."""
        await self.coordinator.async_request_refresh()
