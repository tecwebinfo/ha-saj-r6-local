"""Binary sensor platform for SAJ R6 Local (validated states only)."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import SajR6ConfigEntry
from .const import CONF_DEVICE_ID
from .coordinator import SajR6DataUpdateCoordinator
from .sensor import build_device_info


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SajR6ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up SAJ R6 Local binary sensor entities."""
    coordinator = entry.runtime_data.coordinator
    device_id = entry.data.get(CONF_DEVICE_ID) or entry.unique_id or entry.entry_id
    device_info = build_device_info(entry)

    async_add_entities(
        [
            SajR6ConnectivityBinarySensor(
                coordinator=coordinator,
                device_id=device_id,
                device_info=device_info,
            )
        ]
    )


class SajR6ConnectivityBinarySensor(
    CoordinatorEntity[SajR6DataUpdateCoordinator], BinarySensorEntity
):
    """Binary sensor indicating whether the inverter is reachable via Modbus TCP."""

    _attr_has_entity_name = True
    _attr_translation_key = "communication_status"
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self,
        coordinator: SajR6DataUpdateCoordinator,
        device_id: str,
        device_info: DeviceInfo,
    ) -> None:
        """Initialize the connectivity binary sensor."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{device_id}_communication_status"
        self._attr_device_info = device_info

    @property
    def available(self) -> bool:
        """Always available so 'off' is reported cleanly when inverter sleeps."""
        return True

    @property
    def is_on(self) -> bool:
        """Return True if the last coordinator refresh succeeded."""
        return bool(self.coordinator.last_update_success)
