"""Base entity for Skola24 children."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MANUFACTURER, PORTAL
from .coordinator import Skola24DataUpdateCoordinator

if TYPE_CHECKING:
    from .api import ChildDay


class Skola24Entity(CoordinatorEntity[Skola24DataUpdateCoordinator]):
    """Entity tied to one child, by student guid."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: Skola24DataUpdateCoordinator,
        guid: str,
        name: str,
    ) -> None:
        """Initialize."""
        super().__init__(coordinator)
        self._guid = guid
        day = self.day
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, guid)},
            name=name,
            manufacturer=MANUFACTURER,
            model=day.school if day else None,
            configuration_url=PORTAL,
        )

    @property
    def day(self) -> ChildDay | None:
        """Return the latest data for this child."""
        return self.coordinator.data.get(self._guid)

    @property
    def available(self) -> bool:
        """
        Available while the coordinator has this child.

        The last data stays up after a failed refresh.
        """
        return self._guid in self.coordinator.data
