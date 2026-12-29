"""Security tests verifying read-only enforcement and strict IP validation."""

from __future__ import annotations

import inspect
from ipaddress import IPv4Network
import unittest

from custom_components.saj_r6_local.reader import (
    SajR6ModbusReader,
    SajR6ValidationError,
    validate_private_ipv4,
)
from custom_components.saj_r6_local.registers import (
    MODBUS_BLOCKS,
    ModbusBlock,
    SajR6ProtocolError,
    build_read_holding_frame,
)


class TestSecurityControls(unittest.TestCase):
    """Verify strict read-only protocol enforcement and private IPv4 allowlist."""

    def test_valid_private_ipv4_addresses_accepted(self) -> None:
        self.assertEqual(validate_private_ipv4("10.0.0.1"), "10.0.0.1")
        self.assertEqual(validate_private_ipv4("172.16.5.20"), "172.16.5.20")
        self.assertEqual(validate_private_ipv4("172.31.255.254"), "172.31.255.254")
        self.assertEqual(validate_private_ipv4("192.168.50.10"), "192.168.50.10")
        self.assertEqual(validate_private_ipv4("  192.168.50.10  "), "192.168.50.10")

    def test_public_and_special_ips_rejected(self) -> None:
        invalid_hosts = [
            "",
            "   ",
            "8.8.8.8",
            "1.1.1.1",
            "172.15.0.1",
            "172.32.0.1",
            "127.0.0.1",
            "169.254.1.1",
            "224.0.0.1",
            "0.0.0.0",
            "255.255.255.255",
            "::1",
            "fe80::1",
            "http://192.168.10.20",
            "192.168.10.20:502",
            "192.168.10.20/24",
            "inverter.local",
            "example.com",
            "192.168.10.999",
        ]
        for host in invalid_hosts:
            with self.subTest(host=host):
                with self.assertRaises(SajR6ValidationError):
                    validate_private_ipv4(host)

    def test_non_rfc1918_local_ha_subnet_allowed_only_when_matching(self) -> None:
        local_ha_subnets = (IPv4Network("192.169.0.0/24"),)
        # Same subnet as Home Assistant -> allowed
        self.assertEqual(
            validate_private_ipv4("192.169.0.60", extra_allowed_networks=local_ha_subnets),
            "192.169.0.60",
        )
        # Different non-RFC1918 subnet -> still rejected
        with self.assertRaises(SajR6ValidationError):
            validate_private_ipv4("192.169.1.60", extra_allowed_networks=local_ha_subnets)
        with self.assertRaises(SajR6ValidationError):
            validate_private_ipv4("8.8.8.8", extra_allowed_networks=local_ha_subnets)
        # Overly broad /0 prefix in extra_allowed_networks is ignored defensively
        with self.assertRaises(SajR6ValidationError):
            validate_private_ipv4("8.8.8.8", extra_allowed_networks=(IPv4Network("0.0.0.0/0"),))

    def test_only_three_approved_fc03_frames_exist(self) -> None:
        expected_frames = (
            "00010000000601034000004b",
            "000200000006010340710009",
            "000300000006010340bf0008",
        )
        self.assertEqual(len(MODBUS_BLOCKS), 3)
        for block, expected_hex in zip(MODBUS_BLOCKS, expected_frames, strict=True):
            frame = build_read_holding_frame(block)
            self.assertEqual(frame.hex(), expected_hex)
            # Function Code byte (index 7) MUST be 0x03 (Read Holding Registers)
            self.assertEqual(frame[7], 0x03)

    def test_unapproved_block_is_rejected(self) -> None:
        arbitrary_block = ModbusBlock(
            name="arbitrary",
            start_address=0x9000,
            count=1,
            transaction_id=9,
        )
        with self.assertRaises(SajR6ProtocolError):
            build_read_holding_frame(arbitrary_block)

    def test_reader_exposes_no_write_methods(self) -> None:
        method_names = [
            name.lower()
            for name, _ in inspect.getmembers(SajR6ModbusReader, predicate=inspect.isfunction)
        ]
        forbidden_keywords = ("write", "set_", "reset", "reboot", "command", "raw", "scan")
        for method in method_names:
            for keyword in forbidden_keywords:
                self.assertNotIn(
                    keyword,
                    method,
                    f"Forbidden write/control method detected on reader: {method}",
                )


if __name__ == "__main__":
    unittest.main()
