"""The PensiiNonStop integration."""

from __future__ import annotations

import aiohttp
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_create_clientsession

from .api import PensiiNonStopClient
from .coordinator import PensiiNonStopConfigEntry, PensiiNonStopCoordinator

PLATFORMS: list[Platform] = [Platform.SENSOR]


def create_session(hass: HomeAssistant, *, auto_cleanup: bool = True) -> aiohttp.ClientSession:
    """Dedicated session; cookies are managed by the client (see api.py)."""
    return async_create_clientsession(
        hass, auto_cleanup=auto_cleanup, cookie_jar=aiohttp.DummyCookieJar()
    )


async def async_setup_entry(hass: HomeAssistant, entry: PensiiNonStopConfigEntry) -> bool:
    """Set up PensiiNonStop from a config entry."""
    client = PensiiNonStopClient(
        create_session(hass), entry.data[CONF_USERNAME], entry.data[CONF_PASSWORD]
    )
    coordinator = PensiiNonStopCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: PensiiNonStopConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
