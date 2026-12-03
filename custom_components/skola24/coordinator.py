"""DataUpdateCoordinator for skola24: today's exception and lessons per child."""

from __future__ import annotations

from datetime import timedelta
from typing import TYPE_CHECKING

import httpx
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util.ssl import get_default_context

from .api import (
    ChildDay,
    Skola24ApiClientAuthenticationError,
    Skola24ApiClientError,
    get_timetable,
    lessons_on,
    today_overview,
)
from .client import Skola24Client
from .const import DOMAIN, LOGGER
from .dates import today_stockholm

if TYPE_CHECKING:
    from pathlib import Path

    from homeassistant.core import HomeAssistant

    from .auth import Credentials
    from .data import Skola24ConfigEntry


def build_client(
    hass: HomeAssistant, credentials: Credentials, session_file: Path | None
) -> Skola24Client:
    """
    Return a client with cookie file I/O in the executor.

    The httpx client is ours, not HA's, because it holds this account's cookies
    and is closed on unload. HA warns when its own clients are closed. HA's
    cached SSL context keeps creation off the disk.
    """
    http = httpx.AsyncClient(
        verify=get_default_context(),
        follow_redirects=True,
        timeout=httpx.Timeout(30.0),
    )
    return Skola24Client(
        credentials,
        session_file,
        http=http,
        run_io=hass.async_add_executor_job,
    )


class Skola24DataUpdateCoordinator(DataUpdateCoordinator[dict[str, ChildDay]]):
    """Fetch every child's day; key data by student guid."""

    config_entry: Skola24ConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: Skola24ConfigEntry,
        client: Skola24Client,
    ) -> None:
        """Initialize."""
        super().__init__(
            hass,
            LOGGER,
            config_entry=config_entry,
            name=DOMAIN,
            update_interval=timedelta(minutes=30),
        )
        self.client = client

    async def _async_update_data(self) -> dict[str, ChildDay]:
        """Poll today's message and times, then today's lessons."""
        try:
            days = await today_overview(self.client)
        except Skola24ApiClientAuthenticationError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except Skola24ApiClientError as err:
            raise UpdateFailed(str(err)) from err
        today = today_stockholm()
        for day in days:
            try:
                week = await get_timetable(self.client, child=day.name, date=today)
                day.lessons = lessons_on(week.lessons, today)
            except Exception as err:  # noqa: BLE001
                # The schedule is a bonus. No failure here may hide the rest.
                LOGGER.debug("No timetable for %s: %s", day.name, err)
        return {day.guid: day for day in days}
