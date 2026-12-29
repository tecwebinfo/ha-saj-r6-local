"""The SAJ R6 Local integration."""

from __future__ import annotations

from dataclasses import dataclass
from ipaddress import IPv4Address, IPv4Network
import logging

from homeassistant.components import network as ha_network
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .const import CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL
from .coordinator import SajR6DataUpdateCoordinator
from .reader import SajR6ModbusReader, SajR6ValidationError

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.BINARY_SENSOR]


async def async_get_local_ipv4_networks(hass: HomeAssistant) -> tuple[IPv4Network, ...]:
    """Return active local IPv4 subnets configured on Home Assistant adapters."""
    try:
        adapters = await ha_network.async_get_adapters(hass)
    except Exception:  # noqa: BLE001
        _LOGGER.debug("Could not query Home Assistant network adapters; using RFC 1918 only")
        return ()

    networks: list[IPv4Network] = []
    for adapter in adapters:
        if not adapter.get("enabled", True):
            continue
        for ipv4 in adapter.get("ipv4", ()):
            addr_str = ipv4.get("address")
            prefix = ipv4.get("network_prefix")
            if not addr_str or not isinstance(prefix, int) or prefix < 8 or prefix > 32:
                continue
            try:
                ip = IPv4Address(addr_str)
                if ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_unspecified:
                    continue
                networks.append(IPv4Network(f"{addr_str}/{prefix}", strict=False))
            except ValueError:
                continue
    return tuple(networks)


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

    local_networks = await async_get_local_ipv4_networks(hass)
    try:
        reader = SajR6ModbusReader(host, extra_allowed_networks=local_networks)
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
