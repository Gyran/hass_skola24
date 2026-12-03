"""Skola24 endpoints and headers."""

from logging import Logger, getLogger

LOGGER: Logger = getLogger(__package__)

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36"
)

API_BASE = "https://web.skola24.se/api"
PORTAL = "https://web.skola24.se/"

EXCEPTION_SCOPE = "47b9ccc3-3b42-4c45-a2c9-0e60d11d9dc8"
TIMETABLE_SCOPE = "8a22163c-8662-4535-9050-bc5e1923df48"

EXCEPTION_URL = "https://web.skola24.se/portal/start/timetable/timetable-exception"
VIEWER_URL = "https://web.skola24.se/portal/start/timetable/timetable-viewer"

DEFAULT_HOST = "gavle.skola24.se"

DOMAIN = "skola24"
MANUFACTURER = "Skola24"
