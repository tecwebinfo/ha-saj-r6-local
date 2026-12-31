"""Tests for SajR6DataUpdateCoordinator availability, recovery, and lifecycle."""

from __future__ import annotations

import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from tests.ha_stubs import install_ha_stubs_if_needed

install_ha_stubs_if_needed()

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from custom_components.saj_r6_local import async_setup_entry, async_unload_entry
from custom_components.saj_r6_local.const import CONF_DEVICE_ID, CONF_SCAN_INTERVAL
from custom_components.saj_r6_local.coordinator import SajR6DataUpdateCoordinator
from custom_components.saj_r6_local.diagnostics import async_get_config_entry_diagnostics
from custom_components.saj_r6_local.reader import (
    SajR6ConnectionError,
    SajR6ModbusReader,
)
from custom_components.saj_r6_local.registers import decode_blocks
from tests.fixtures.synthetic_frames import (
    SYNTHETIC_ENERGY_REGS,
    SYNTHETIC_PV_REGS,
    SYNTHETIC_STATUS_REGS,
)


class TestSajR6Coordinator(unittest.IsolatedAsyncioTestCase):
    """Test polling, offline behavior, recovery, unload, and diagnostics redaction."""

    def _sample_data(self):
        return decode_blocks(
            SYNTHETIC_STATUS_REGS, SYNTHETIC_PV_REGS, SYNTHETIC_ENERGY_REGS
        )

    async def test_unavailable_never_turns_into_zero_and_recovers(self) -> None:
        hass = HomeAssistant()
        entry = ConfigEntry(
            entry_id="e1",
            data={
                CONF_NAME: "Solar",
                CONF_HOST: "192.168.50.10",
                CONF_SCAN_INTERVAL: 60,
                CONF_DEVICE_ID: "dev_001",
            },
        )
        reader = MagicMock(spec=SajR6ModbusReader)
        reader.async_read = AsyncMock(
            side_effect=[
                self._sample_data(),
                SajR6ConnectionError("Inverter sleeping at night"),
                SajR6ConnectionError("Still sleeping"),
                self._sample_data(),
            ]
        )

        coordinator = SajR6DataUpdateCoordinator(hass, entry, reader, 60, retry_delay=0.0)

        # 1. First poll succeeds
        await coordinator.async_refresh()
        self.assertTrue(coordinator.last_update_success)
        self.assertIsNotNone(coordinator.last_successful_update)
        self.assertEqual(coordinator.data.ac_power, 4050)

        # 2. Nighttime offline -> retries once while previously online, then marks unavailable
        reader.async_read = AsyncMock(
            side_effect=[
                SajR6ConnectionError("Inverter sleeping at night (attempt 1)"),
                SajR6ConnectionError("Inverter sleeping at night (attempt 2)"),
                SajR6ConnectionError("Still sleeping (no retry when already offline)"),
                self._sample_data(),
            ]
        )
        await coordinator.async_refresh()
        self.assertFalse(coordinator.last_update_success)
        self.assertTrue(coordinator._unavailable_logged)
        self.assertEqual(reader.async_read.await_count, 2)

        # 3. Repeated offline poll stays quiet and does NOT retry when already offline
        await coordinator.async_refresh()
        self.assertFalse(coordinator.last_update_success)
        self.assertEqual(reader.async_read.await_count, 3)

        # 4. Morning recovery -> automatically recovers
        await coordinator.async_refresh()
        self.assertTrue(coordinator.last_update_success)
        self.assertFalse(coordinator._unavailable_logged)
        self.assertEqual(coordinator.data.ac_power, 4050)

    async def test_transient_daytime_drop_retries_once_without_unavailable_blip(self) -> None:
        hass = HomeAssistant()
        entry = ConfigEntry(
            entry_id="e_retry",
            data={
                CONF_NAME: "Solar",
                CONF_HOST: "192.168.50.15",
                CONF_SCAN_INTERVAL: 60,
                CONF_DEVICE_ID: "dev_retry",
            },
        )
        reader = MagicMock(spec=SajR6ModbusReader)
        reader.async_read = AsyncMock(
            side_effect=[
                self._sample_data(),
                SajR6ConnectionError("Brief Wi-Fi cloud sync drop"),
                self._sample_data(),
            ]
        )
        coordinator = SajR6DataUpdateCoordinator(hass, entry, reader, 60, retry_delay=0.0)

        await coordinator.async_refresh()
        self.assertTrue(coordinator.last_update_success)

        # Transient error while online recovers transparently on the single retry
        await coordinator.async_refresh()
        self.assertTrue(coordinator.last_update_success)
        self.assertEqual(reader.async_read.await_count, 3)
        self.assertEqual(coordinator.data.ac_power, 4050)

    async def test_setup_entry_and_unload_entry_lifecycle(self) -> None:
        hass = HomeAssistant()
        entry = ConfigEntry(
            entry_id="e_lifecycle",
            title="Solar Plant",
            data={
                CONF_NAME: "Solar Plant",
                CONF_HOST: "192.168.50.11",
                CONF_SCAN_INTERVAL: 60,
                CONF_DEVICE_ID: "dev_lifecycle",
            },
        )

        with patch(
            "custom_components.saj_r6_local.SajR6ModbusReader.async_read",
            new=AsyncMock(return_value=self._sample_data()),
        ):
            ok = await async_setup_entry(hass, entry)

        self.assertTrue(ok)
        self.assertIsNotNone(entry.runtime_data)
        self.assertEqual(len(hass.config_entries.forwarded), 1)

        # Diagnostics must redact sensitive keys (host, device_id)
        diag = await async_get_config_entry_diagnostics(hass, entry)
        self.assertEqual(diag["entry"]["data"][CONF_HOST], "**REDACTED**")
        self.assertEqual(diag["entry"]["data"][CONF_DEVICE_ID], "**REDACTED**")
        self.assertTrue(diag["integration"]["read_only"])

        unloaded = await async_unload_entry(hass, entry)
        self.assertTrue(unloaded)
        self.assertEqual(len(hass.config_entries.unloaded), 1)

    async def test_setup_entry_raises_not_ready_when_offline(self) -> None:
        hass = HomeAssistant()
        entry = ConfigEntry(
            entry_id="e_offline",
            data={
                CONF_NAME: "Solar",
                CONF_HOST: "192.168.50.12",
                CONF_SCAN_INTERVAL: 60,
                CONF_DEVICE_ID: "dev_offline",
            },
        )

        with patch(
            "custom_components.saj_r6_local.SajR6ModbusReader.async_read",
            new=AsyncMock(side_effect=SajR6ConnectionError("offline")),
        ):
            with self.assertRaises(ConfigEntryNotReady):
                await async_setup_entry(hass, entry)


if __name__ == "__main__":
    unittest.main()
