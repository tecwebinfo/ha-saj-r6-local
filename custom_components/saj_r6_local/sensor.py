"""Sensor platform for SAJ R6 Local."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    CONF_NAME,
    PERCENTAGE,
    EntityCategory,
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfEnergy,
    UnitOfFrequency,
    UnitOfPower,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import SajR6ConfigEntry
from .const import (
    CONF_DEVICE_ID,
    DEFAULT_NAME,
    DOMAIN,
    MANUFACTURER,
    MODEL,
    VERSION,
)
from .coordinator import SajR6DataUpdateCoordinator
from .registers import InverterData


@dataclass(frozen=True, kw_only=True)
class SajR6SensorEntityDescription(SensorEntityDescription):
    """Describe a SAJ R6 Local sensor entity."""

    value_fn: Callable[[InverterData], int | float | None]


SENSOR_DESCRIPTIONS: tuple[SajR6SensorEntityDescription, ...] = (
    # --- Core AC & Grid sensors ---
    SajR6SensorEntityDescription(
        key="ac_power",
        translation_key="ac_power",
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPower.WATT,
        suggested_display_precision=0,
        value_fn=lambda data: data.ac_power,
    ),
    SajR6SensorEntityDescription(
        key="dc_power",
        translation_key="dc_power",
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPower.WATT,
        suggested_display_precision=0,
        value_fn=lambda data: data.dc_power,
    ),
    SajR6SensorEntityDescription(
        key="grid_voltage",
        translation_key="grid_voltage",
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        suggested_display_precision=1,
        value_fn=lambda data: data.grid_voltage,
    ),
    SajR6SensorEntityDescription(
        key="grid_current",
        translation_key="grid_current",
        device_class=SensorDeviceClass.CURRENT,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        suggested_display_precision=2,
        value_fn=lambda data: data.grid_current,
    ),
    SajR6SensorEntityDescription(
        key="frequency",
        translation_key="frequency",
        device_class=SensorDeviceClass.FREQUENCY,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfFrequency.HERTZ,
        suggested_display_precision=2,
        value_fn=lambda data: data.frequency,
    ),
    SajR6SensorEntityDescription(
        key="inverter_temperature",
        translation_key="inverter_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        suggested_display_precision=1,
        value_fn=lambda data: data.inverter_temperature,
    ),
    # --- PV1 sensors ---
    SajR6SensorEntityDescription(
        key="pv1_voltage",
        translation_key="pv1_voltage",
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        suggested_display_precision=1,
        value_fn=lambda data: data.pv1_voltage,
    ),
    SajR6SensorEntityDescription(
        key="pv1_current",
        translation_key="pv1_current",
        device_class=SensorDeviceClass.CURRENT,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        suggested_display_precision=2,
        value_fn=lambda data: data.pv1_current,
    ),
    SajR6SensorEntityDescription(
        key="pv1_power",
        translation_key="pv1_power",
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPower.WATT,
        suggested_display_precision=0,
        value_fn=lambda data: data.pv1_power,
    ),
    # --- PV2 sensors ---
    SajR6SensorEntityDescription(
        key="pv2_voltage",
        translation_key="pv2_voltage",
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        suggested_display_precision=1,
        value_fn=lambda data: data.pv2_voltage,
    ),
    SajR6SensorEntityDescription(
        key="pv2_current",
        translation_key="pv2_current",
        device_class=SensorDeviceClass.CURRENT,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        suggested_display_precision=2,
        value_fn=lambda data: data.pv2_current,
    ),
    SajR6SensorEntityDescription(
        key="pv2_power",
        translation_key="pv2_power",
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPower.WATT,
        suggested_display_precision=0,
        value_fn=lambda data: data.pv2_power,
    ),
    # --- PV3 sensors ---
    SajR6SensorEntityDescription(
        key="pv3_voltage",
        translation_key="pv3_voltage",
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        suggested_display_precision=1,
        value_fn=lambda data: data.pv3_voltage,
    ),
    SajR6SensorEntityDescription(
        key="pv3_current",
        translation_key="pv3_current",
        device_class=SensorDeviceClass.CURRENT,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        suggested_display_precision=2,
        value_fn=lambda data: data.pv3_current,
    ),
    SajR6SensorEntityDescription(
        key="pv3_power",
        translation_key="pv3_power",
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPower.WATT,
        suggested_display_precision=0,
        value_fn=lambda data: data.pv3_power,
    ),
    # --- Energy accumulator sensors (TOTAL_INCREASING for Energy Dashboard) ---
    SajR6SensorEntityDescription(
        key="energy_today",
        translation_key="energy_today",
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=2,
        value_fn=lambda data: data.energy_today,
    ),
    SajR6SensorEntityDescription(
        key="energy_month",
        translation_key="energy_month",
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=2,
        value_fn=lambda data: data.energy_month,
    ),
    SajR6SensorEntityDescription(
        key="energy_year",
        translation_key="energy_year",
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=2,
        value_fn=lambda data: data.energy_year,
    ),
    SajR6SensorEntityDescription(
        key="energy_lifetime",
        translation_key="energy_lifetime",
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=2,
        value_fn=lambda data: data.energy_lifetime,
    ),
    # --- Validated derived sensors ---
    SajR6SensorEntityDescription(
        key="conversion_efficiency",
        translation_key="conversion_efficiency",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        suggested_display_precision=1,
        icon="mdi:solar-power",
        value_fn=lambda data: data.conversion_efficiency,
    ),
    SajR6SensorEntityDescription(
        key="rated_power_utilization",
        translation_key="rated_power_utilization",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        suggested_display_precision=1,
        icon="mdi:gauge",
        value_fn=lambda data: data.rated_power_utilization,
    ),
    SajR6SensorEntityDescription(
        key="mppt_imbalance",
        translation_key="mppt_imbalance",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        suggested_display_precision=1,
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:scale-unbalanced",
        value_fn=lambda data: data.mppt_imbalance,
    ),
)


def build_device_info(entry: SajR6ConfigEntry) -> DeviceInfo:
    """Build shared DeviceInfo using permanent device_id (independent of IP)."""
    device_id = entry.data.get(CONF_DEVICE_ID) or entry.unique_id or entry.entry_id
    device_name = entry.data.get(CONF_NAME, entry.title or DEFAULT_NAME)
    return DeviceInfo(
        identifiers={(DOMAIN, device_id)},
        name=device_name,
        manufacturer=MANUFACTURER,
        model=MODEL,
        sw_version=VERSION,
    )


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SajR6ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up SAJ R6 Local sensor entities from a config entry."""
    coordinator = entry.runtime_data.coordinator
    device_id = entry.data.get(CONF_DEVICE_ID) or entry.unique_id or entry.entry_id
    device_info = build_device_info(entry)

    entities: list[SensorEntity] = [
        SajR6Sensor(
            coordinator=coordinator,
            description=description,
            device_id=device_id,
            device_info=device_info,
        )
        for description in SENSOR_DESCRIPTIONS
    ]
    entities.append(
        SajR6LastUpdateSensor(
            coordinator=coordinator,
            device_id=device_id,
            device_info=device_info,
        )
    )
    async_add_entities(entities)


class SajR6Sensor(CoordinatorEntity[SajR6DataUpdateCoordinator], SensorEntity):
    """Representation of a SAJ R6 Local telemetry sensor."""

    entity_description: SajR6SensorEntityDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: SajR6DataUpdateCoordinator,
        description: SajR6SensorEntityDescription,
        device_id: str,
        device_info: DeviceInfo,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{device_id}_{description.key}"
        self._attr_device_info = device_info

    @property
    def native_value(self) -> int | float | None:
        """Return the current sensor value from coordinator data."""
        if self.coordinator.data is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)


class SajR6LastUpdateSensor(
    CoordinatorEntity[SajR6DataUpdateCoordinator], SensorEntity
):
    """Diagnostic sensor recording the timestamp of the last successful poll."""

    _attr_has_entity_name = True
    _attr_translation_key = "last_successful_update"
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self,
        coordinator: SajR6DataUpdateCoordinator,
        device_id: str,
        device_info: DeviceInfo,
    ) -> None:
        """Initialize the last-update diagnostic sensor."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{device_id}_last_successful_update"
        self._attr_device_info = device_info

    @property
    def available(self) -> bool:
        """Remain available even when the inverter is offline at night."""
        return self.coordinator.last_successful_update is not None

    @property
    def native_value(self) -> datetime | None:
        """Return UTC timestamp of the last successful Modbus read."""
        return self.coordinator.last_successful_update
