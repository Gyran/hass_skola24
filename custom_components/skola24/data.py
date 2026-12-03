"""Custom types for skola24."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry

    from .client import Skola24Client
    from .coordinator import Skola24DataUpdateCoordinator

type Skola24ConfigEntry = ConfigEntry[Skola24Data]


@dataclass
class Skola24Data:
    """Runtime data for one config entry."""

    client: Skola24Client
    coordinator: Skola24DataUpdateCoordinator
