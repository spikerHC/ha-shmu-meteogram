"""Config flow for the SHMÚ Meteogram integration."""

from __future__ import annotations

from datetime import datetime, timezone
import re
from typing import Any

import aiohttp
import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    CONF_LOCATION_ID,
    CONF_LOCATION_NAME,
    DEFAULT_LOCATION_ID,
    DEFAULT_LOCATION_NAME,
    DOMAIN,
    PRODUCTS,
)
from .coordinator import async_find_latest

_ID_IN_URL = re.compile(r"nwp_mesto=(\d+)")


def parse_location_id(value: str) -> int | None:
    """Accept a plain id or a whole shmu.sk URL containing nwp_mesto=."""
    value = value.strip()
    if match := _ID_IN_URL.search(value):
        return int(match.group(1))
    if value.isdigit():
        return int(value)
    return None


class ShmuMeteogramConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the location."""
        errors: dict[str, str] = {}

        if user_input is not None:
            location_id = parse_location_id(str(user_input[CONF_LOCATION_ID]))
            name = user_input[CONF_LOCATION_NAME].strip()
            if location_id is None:
                errors[CONF_LOCATION_ID] = "invalid_id"
            else:
                await self.async_set_unique_id(str(location_id))
                self._abort_if_unique_id_configured()
                session = async_get_clientsession(self.hass)
                aladin = next(p for p in PRODUCTS if p.key == "aladin")
                try:
                    found = await async_find_latest(
                        session, aladin, location_id, datetime.now(timezone.utc)
                    )
                except (aiohttp.ClientError, TimeoutError):
                    errors["base"] = "cannot_connect"
                else:
                    if found is None:
                        errors[CONF_LOCATION_ID] = "unknown_location"
                    else:
                        return self.async_create_entry(
                            title=name,
                            data={
                                CONF_LOCATION_ID: location_id,
                                CONF_LOCATION_NAME: name,
                            },
                        )

        defaults = user_input or {
            CONF_LOCATION_ID: str(DEFAULT_LOCATION_ID),
            CONF_LOCATION_NAME: DEFAULT_LOCATION_NAME,
        }
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_LOCATION_NAME, default=defaults[CONF_LOCATION_NAME]
                ): str,
                vol.Required(
                    CONF_LOCATION_ID, default=str(defaults[CONF_LOCATION_ID])
                ): str,
            }
        )
        return self.async_show_form(
            step_id="user", data_schema=schema, errors=errors
        )
