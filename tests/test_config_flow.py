"""Tests for SAJ R6 Local ConfigFlow, ReconfigureFlow, and OptionsFlow."""

from __future__ import annotations

from ipaddress import IPv4Network
import unittest
from unittest.mock import AsyncMock, patch

from tests.ha_stubs import install_ha_stubs_if_needed

install_ha_stubs_if_needed()

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_NAME

from custom_components.saj_r6_local.config_flow import SajR6ConfigFlow
from custom_components.saj_r6_local.const import CONF_DEVICE_ID, CONF_SCAN_INTERVAL
from custom_components.saj_r6_local.reader import SajR6ConnectionError
from custom_components.saj_r6_local.registers import (
    SajR6ProtocolError,
    decode_blocks,
)
from tests.fixtures.synthetic_frames import (
    SYNTHETIC_ENERGY_REGS,
    SYNTHETIC_PV_REGS,
    SYNTHETIC_STATUS_REGS,
)


class TestSajR6ConfigFlow(unittest.IsolatedAsyncioTestCase):
    """Test user setup, validation, duplicate prevention, reconfigure, and options."""

    def _sample_data(self):
        return decode_blocks(
            SYNTHETIC_STATUS_REGS, SYNTHETIC_PV_REGS, SYNTHETIC_ENERGY_REGS
        )

    async def test_user_flow_success_creates_entry_with_permanent_device_id(self) -> None:
        flow = SajR6ConfigFlow()

        with patch(
            "custom_components.saj_r6_local.config_flow.SajR6ModbusReader.async_validate_connection",
            new=AsyncMock(return_value=self._sample_data()),
        ):
            result = await flow.async_step_user(
                {
                    CONF_NAME: "Solar Garage",
                    CONF_HOST: "192.168.50.25",
                    CONF_SCAN_INTERVAL: 60,
                }
            )

        self.assertEqual(result["type"], "create_entry")
        self.assertEqual(result["title"], "Solar Garage")
        self.assertEqual(result["data"][CONF_HOST], "192.168.50.25")
        self.assertEqual(result["data"][CONF_SCAN_INTERVAL], 60)
        # Permanent UUID must be independent from the IP address
        device_id = result["data"][CONF_DEVICE_ID]
        self.assertTrue(device_id)
        self.assertNotIn("192.168.50.25", device_id)

    async def test_user_flow_rejects_public_ip(self) -> None:
        flow = SajR6ConfigFlow()
        result = await flow.async_step_user(
            {
                CONF_NAME: "Solar",
                CONF_HOST: "8.8.8.8",
                CONF_SCAN_INTERVAL: 60,
            }
        )
        self.assertEqual(result["type"], "form")
        self.assertEqual(result["errors"]["base"], "invalid_host")

    async def test_user_flow_prevents_duplicate_host(self) -> None:
        flow = SajR6ConfigFlow()
        existing = ConfigEntry(
            entry_id="existing_1",
            data={
                CONF_NAME: "Existing",
                CONF_HOST: "192.168.50.25",
                CONF_SCAN_INTERVAL: 60,
                CONF_DEVICE_ID: "fixed_uuid_1",
            },
            unique_id="fixed_uuid_1",
        )
        flow._entries.append(existing)

        result = await flow.async_step_user(
            {
                CONF_NAME: "Duplicate",
                CONF_HOST: "192.168.50.25",
                CONF_SCAN_INTERVAL: 60,
            }
        )
        self.assertEqual(result["type"], "abort")
        self.assertEqual(result["reason"], "already_configured")

    async def test_user_flow_handles_connection_and_protocol_errors(self) -> None:
        flow = SajR6ConfigFlow()

        with patch(
            "custom_components.saj_r6_local.config_flow.SajR6ModbusReader.async_validate_connection",
            new=AsyncMock(side_effect=SajR6ConnectionError("unreachable")),
        ):
            res_conn = await flow.async_step_user(
                {
                    CONF_NAME: "Solar",
                    CONF_HOST: "192.168.50.25",
                    CONF_SCAN_INTERVAL: 60,
                }
            )
        self.assertEqual(res_conn["errors"]["base"], "cannot_connect")

        with patch(
            "custom_components.saj_r6_local.config_flow.SajR6ModbusReader.async_validate_connection",
            new=AsyncMock(side_effect=SajR6ProtocolError("bad frame")),
        ):
            res_proto = await flow.async_step_user(
                {
                    CONF_NAME: "Solar",
                    CONF_HOST: "192.168.50.25",
                    CONF_SCAN_INTERVAL: 60,
                }
            )
        self.assertEqual(res_proto["errors"]["base"], "invalid_response")

    async def test_reconfigure_updates_ip_preserving_device_id(self) -> None:
        flow = SajR6ConfigFlow()
        entry = ConfigEntry(
            entry_id="entry_abc",
            data={
                CONF_NAME: "Solar",
                CONF_HOST: "192.168.50.25",
                CONF_SCAN_INTERVAL: 60,
                CONF_DEVICE_ID: "permanent_uuid_xyz",
            },
            unique_id="permanent_uuid_xyz",
        )
        flow._entries.append(entry)
        flow._reconfigure_entry = entry

        with patch(
            "custom_components.saj_r6_local.config_flow.SajR6ModbusReader.async_validate_connection",
            new=AsyncMock(return_value=self._sample_data()),
        ):
            result = await flow.async_step_reconfigure(
                {
                    CONF_HOST: "192.168.50.99",
                    CONF_SCAN_INTERVAL: 120,
                }
            )

        self.assertEqual(result["type"], "abort")
        self.assertEqual(result["reason"], "reconfigure_successful")
        self.assertEqual(entry.data[CONF_HOST], "192.168.50.99")
        self.assertEqual(entry.data[CONF_SCAN_INTERVAL], 120)
        self.assertEqual(entry.data[CONF_DEVICE_ID], "permanent_uuid_xyz")

    async def test_user_flow_accepts_non_rfc1918_on_local_ha_subnet(self) -> None:
        flow = SajR6ConfigFlow()

        with (
            patch(
                "custom_components.saj_r6_local.config_flow.async_get_local_ipv4_networks",
                new=AsyncMock(return_value=(IPv4Network("192.169.0.0/24"),)),
            ),
            patch(
                "custom_components.saj_r6_local.config_flow.SajR6ModbusReader.async_validate_connection",
                new=AsyncMock(return_value=self._sample_data()),
            ),
        ):
            result = await flow.async_step_user(
                {
                    CONF_NAME: "Solar Custom LAN",
                    CONF_HOST: "192.169.0.60",
                    CONF_SCAN_INTERVAL: 60,
                }
            )

        self.assertEqual(result["type"], "create_entry")
        self.assertEqual(result["data"][CONF_HOST], "192.169.0.60")

    async def test_options_flow_updates_scan_interval(self) -> None:
        entry = ConfigEntry(
            entry_id="entry_opt",
            data={CONF_HOST: "10.0.0.50", CONF_SCAN_INTERVAL: 60},
        )
        opt_flow = SajR6ConfigFlow.async_get_options_flow(entry)
        res = await opt_flow.async_step_init({CONF_SCAN_INTERVAL: 300})
        self.assertEqual(res["type"], "create_entry")
        self.assertEqual(res["data"][CONF_SCAN_INTERVAL], 300)


if __name__ == "__main__":
    unittest.main()
