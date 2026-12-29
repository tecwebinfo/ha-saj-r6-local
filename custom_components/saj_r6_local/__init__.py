"""The SAJ R6 Local integration."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .const import CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL
from .coordinator import SajR6DataUpdateCoordinator
from .reader import SajR6ModbusReader, SajR6ValidationError

PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.BINARY_SENSOR]


@dataclass(slots=True)
class SajR6RuntimeData:
    """Runtime data stored in ConfigEntry.runtime_data."""

    reader: SajR6ModbusReader
    coordinator: SajR6DataUpdateCoordinator


type SajR6ConfigEntry = ConfigEntry[SajR6RuntimeData]


async def async_setup_entry(hass: HomeAssistant, entry: SajR6ConfigEntry) -> bool:
    """Set up SAJ R6 Local from a config entry."""
    host: str = entry.data[CONF_HOST]
    scan_interval: int = int(
        entry.options.get(
            CONF_SCAN_INTERVAL,
            entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
        )
    )

    try:
        reader = SajR6ModbusReader(host)
    except SajR6ValidationError as err:
        raise ConfigEntryNotReady(f"Invalid host configuration: {err}") from err

    coordinator = SajR6DataUpdateCoordinator(
        hass=hass,
        config_entry=entry,
        reader=reader,
        scan_interval=scan_interval,
    )

    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = SajR6RuntimeData(
        reader=reader,
        coordinator=coordinator,
    )

    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: SajR6ConfigEntry) -> bool:
    """Unload a SAJ R6 Local config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _async_update_listener(
    hass: HomeAssistant, entry: SajR6ConfigEntry
) -> None:
    """Reload config entry when options are updated."""
    await hass.config_entries.async_reload(entry.entry_id)
