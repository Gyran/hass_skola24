"""Shared fixtures for Skola24 tests."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.skola24.api import (
    ChildDay,
    Lesson,
    SaveResult,
    Timetable,
)
from custom_components.skola24.const import DOMAIN
from custom_components.skola24.students import Child, ClockSpan

GUID = "guid-1"
HOST = "gavle.skola24.se"
USERNAME = "parent"


def child_day() -> ChildDay:
    """Return one child's day as the API layer hands it over."""
    return ChildDay(
        guid=GUID,
        name="Alva Andersson",
        school="Förskola A",
        date="2026-11-20",
        message="Hämtas av mormor",
        exception_times=[ClockSpan("08:00", "15:00")],
        ordinary_times=[ClockSpan("07:30", "16:30")],
    )


@pytest.fixture(autouse=True)
def _enable_custom_integrations(enable_custom_integrations):
    """Let HA load custom_components/skola24."""


@pytest.fixture
def mock_entry() -> MockConfigEntry:
    """Return a config entry with stored credentials."""
    return MockConfigEntry(
        domain=DOMAIN,
        unique_id=f"{USERNAME}@{HOST}",
        title=USERNAME,
        data={
            CONF_USERNAME: USERNAME,
            CONF_PASSWORD: "password123",
            CONF_HOST: HOST,
        },
    )


@pytest.fixture
def mock_api():
    """Patch the API layer: children, the day, the timetable, saving a note."""
    week = Timetable(
        child="Alva Andersson",
        school="A",
        week=47,
        year=2026,
        lessons=[
            Lesson(
                day=day,
                weekday="",
                start="00:00",
                end="23:59",
                title="SV",
                details=["Sal 1"],
            )
            for day in range(1, 8)
        ],
    )
    saved = SaveResult(child="Alva Andersson", date="", message="", confirmation="")
    with (
        patch(
            "custom_components.skola24.config_flow.list_children",
            AsyncMock(return_value=[Child("Alva Andersson", "Förskola A")]),
        ) as children,
        patch(
            "custom_components.skola24.coordinator.today_overview",
            AsyncMock(side_effect=lambda _client: [child_day()]),
        ) as overview,
        patch(
            "custom_components.skola24.coordinator.get_timetable",
            AsyncMock(return_value=week),
        ) as timetable,
        patch(
            "custom_components.skola24.text.set_temporary_change_message",
            AsyncMock(return_value=saved),
        ) as save,
    ):
        yield {
            "children": children,
            "overview": overview,
            "timetable": timetable,
            "save": save,
        }
