"""Tests for SAJ R6 Local sensor and binary_sensor entities."""

from __future__ import annotations

import unittest
from unittest.mock import AsyncMock, MagicMock

from tests.ha_stubs import install_ha_stubs_if_needed

install_ha_stubs_if_needed()

from homeassistant.components.binary_sensor import BinarySensorDeviceClass
from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_NAME
from homeassistant.core import HomeAssistant

from custom_components.saj_r6_local import SajR6RuntimeData
from custom_components.saj_r6_local.binary_sensor import (
    async_setup_entry as async_setup_binary_sensors,
)
from custom_components.saj_r6_local.const import CONF_DEVICE_ID, CONF_SCAN_INTERVAL
from custom_components.saj_r6_local.coordinator import SajR6DataUpdateCoordinator
from custom_components.saj_r6_local.reader import (
    SajR6ConnectionError,
    SajR6ModbusReader,
)
from custom_components.saj_r6_local.registers import decode_blocks
from custom_components.saj_r6_local.sensor import (
    async_setup_entry as async_setup_sensors,
)
from tests.fixtures.synthetic_frames import (
    SYNTHETIC_ENERGY_REGS,
    SYNTHETIC_PV_REGS,
    SYNTHETIC_STATUS_REGS,
)


class TestSajR6Sensors(unittest.IsolatedAsyncioTestCase):
    """Verify entity creation, shared coordinator, unique IDs, and device classes."""

    async def test_all_entities_share_coordinator_and_preserve_unique_ids(self) -> None:
        hass = HomeAssistant()
        sample = decode_blocks(
            SYNTHETIC_STATUS_REGS, SYNTHETIC_PV_REGS, SYNTHETIC_ENERGY_REGS
        )
        entry = ConfigEntry(
            entry_id="entry_sensors",
            title="Solar R6",
            data={
                CONF_NAME: "Solar R6",
                CONF_HOST: "192.168.50.30",
                CONF_SCAN_INTERVAL: 60,
                CONF_DEVICE_ID: "stable_device_uuid_42",
            },
            unique_id="stable_device_uuid_42",
        )
        reader = MagicMock(spec=SajR6ModbusReader)
        reader.async_read = AsyncMock(return_value=sample)
        coordinator = SajR6DataUpdateCoordinator(hass, entry, reader, 60)
        await coordinator.async_refresh()
        entry.runtime_data = SajR6RuntimeData(reader=reader, coordinator=coordinator)

        sensors = []
        await async_setup_sensors(hass, entry, lambda ents: sensors.extend(ents))

        binary_sensors = []
        await async_setup_binary_sensors(
            hass, entry, lambda ents: binary_sensors.extend(ents)
        )

        # 18 mandatory + 1 temperature + 3 derived + 1 last_successful_update = 23 sensors
        self.assertEqual(len(sensors), 23)
        self.assertEqual(len(binary_sensors), 1)

        # Every entity shares the exact same coordinator instance
        for entity in [*sensors, *binary_sensors]:
            self.assertIs(entity.coordinator, coordinator)
            # Unique IDs use permanent device_id, never the IP address
            self.assertTrue(entity.unique_id.startswith("stable_device_uuid_42_"))
            self.assertNotIn("192.168.50.30", entity.unique_id)

        by_key = {
            s.unique_id.removeprefix("stable_device_uuid_42_"): s for s in sensors
        }

        # Verify mandatory 18 sensor values and classes
        self.assertEqual(by_key["ac_power"].native_value, 4050)
        self.assertEqual(by_key["ac_power"].entity_description.device_class, SensorDeviceClass.POWER)
        self.assertEqual(by_key["ac_power"].entity_description.state_class, SensorStateClass.MEASUREMENT)

        self.assertEqual(by_key["dc_power"].native_value, 4200)
        self.assertEqual(by_key["grid_voltage"].native_value, 220.5)
        self.assertEqual(by_key["grid_current"].native_value, 18.5)
        self.assertEqual(by_key["frequency"].native_value, 60.0)
        self.assertEqual(by_key["inverter_temperature"].native_value, 52.5)
        self.assertEqual(
            by_key["inverter_temperature"].entity_description.device_class,
            SensorDeviceClass.TEMPERATURE,
        )
        self.assertEqual(
            by_key["inverter_temperature"].entity_description.state_class,
            SensorStateClass.MEASUREMENT,
        )
        self.assertEqual(by_key["pv1_power"].native_value, 1400)
        self.assertEqual(by_key["pv2_power"].native_value, 1430)
        self.assertEqual(by_key["pv3_power"].native_value, 1370)

        for energy_key, expected in (
            ("energy_today", 20.0),
            ("energy_month", 655.36),
            ("energy_year", 10000.0),
            ("energy_lifetime", 25000.0),
        ):
            ent = by_key[energy_key]
            self.assertEqual(ent.native_value, expected)
            self.assertEqual(ent.entity_description.device_class, SensorDeviceClass.ENERGY)
            self.assertEqual(ent.entity_description.state_class, SensorStateClass.TOTAL_INCREASING)

        # Verify connectivity binary sensor transitions to False when offline
        conn_sensor = binary_sensors[0]
        self.assertEqual(conn_sensor._attr_device_class, BinarySensorDeviceClass.CONNECTIVITY)
        self.assertTrue(conn_sensor.available)
        self.assertTrue(conn_sensor.is_on)

        reader.async_read = AsyncMock(side_effect=SajR6ConnectionError("night"))
        await coordinator.async_refresh()
        self.assertTrue(conn_sensor.available)
        self.assertFalse(conn_sensor.is_on)
        self.assertFalse(by_key["ac_power"].available)
        self.assertTrue(by_key["last_successful_update"].available)


if __name__ == "__main__":
    unittest.main()
