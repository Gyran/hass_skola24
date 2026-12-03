"""Config flow for Skola24: username, password and host."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME

from .api import (
    Skola24ApiClientAuthenticationError,
    Skola24ApiClientError,
    Skola24ApiClientNoChildrenError,
    list_children,
)
from .auth import Credentials
from .const import DEFAULT_HOST, DOMAIN, LOGGER
from .coordinator import build_client

if TYPE_CHECKING:
    from collections.abc import Mapping

    from homeassistant.core import HomeAssistant

_USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_USERNAME): str,
        vol.Required(CONF_PASSWORD): str,
        vol.Required(CONF_HOST, default=DEFAULT_HOST): str,
    }
)
_REAUTH_SCHEMA = vol.Schema({vol.Required(CONF_PASSWORD): str})


async def _login_error(
    hass: HomeAssistant, username: str, password: str, host: str
) -> str | None:
    """Log in and list the children. Return an error key, or None when it works."""
    client = build_client(
        hass,
        Credentials(username=username, password=password, host=host),
        None,
    )
    try:
        children = await list_children(client)
    except Skola24ApiClientAuthenticationError as err:
        LOGGER.warning("Auth failed during setup: %s", err)
        return "auth"
    except Skola24ApiClientNoChildrenError:
        return "no_devices"
    except Skola24ApiClientError as err:
        LOGGER.error("API error during setup: %s", err)
        return "connection"
    except Exception:  # noqa: BLE001
        LOGGER.exception("Unexpected error during setup")
        return "unknown"
    finally:
        await client.aclose()
    return None if children else "no_devices"


class Skola24ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Skola24."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}
        if user_input is not None:
            username = user_input[CONF_USERNAME].strip()
            password = user_input[CONF_PASSWORD]
            host = user_input[CONF_HOST].strip() or DEFAULT_HOST
            error = await _login_error(self.hass, username, password, host)
            if error:
                errors["base"] = error
            else:
                await self.async_set_unique_id(f"{username.lower()}@{host}")
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=username,
                    data={
                        CONF_USERNAME: username,
                        CONF_PASSWORD: password,
                        CONF_HOST: host,
                    },
                )
        return self.async_show_form(
            step_id="user",
            data_schema=_USER_SCHEMA,
            errors=errors,
        )

    async def async_step_reauth(
        self,
        entry_data: Mapping[str, Any],  # noqa: ARG002
    ) -> config_entries.ConfigFlowResult:
        """Handle reauth when the password stops working."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Ask for the new password, then update and reload the entry."""
        reauth_entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            password = user_input[CONF_PASSWORD]
            error = await _login_error(
                self.hass,
                reauth_entry.data[CONF_USERNAME],
                password,
                reauth_entry.data.get(CONF_HOST, DEFAULT_HOST),
            )
            if error:
                errors["base"] = error
            else:
                return self.async_update_reload_and_abort(
                    reauth_entry,
                    data_updates={CONF_PASSWORD: password},
                )
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=_REAUTH_SCHEMA,
            errors=errors,
            description_placeholders={"username": reauth_entry.data[CONF_USERNAME]},
        )
