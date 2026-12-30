"""Tests for Modbus register decoding, sentinel handling, and unit conversion."""

from __future__ import annotations

import unittest

from custom_components.saj_r6_local.registers import (
    BLOCK_ENERGY,
    BLOCK_PV,
    BLOCK_STATUS,
    SajR6DataError,
    decode_blocks,
    decode_int16,
    decode_uint16,
    decode_uint32,
)
from tests.fixtures.synthetic_frames import (
    SYNTHETIC_ENERGY_REGS,
    SYNTHETIC_PV_REGS,
    SYNTHETIC_STATUS_REGS,
)


class TestRegisterDecoding(unittest.TestCase):
    """Test UInt16/UInt32 decoding, scaling, derived metrics, and sentinels."""

    def test_decode_uint16_scaling_and_sentinel(self) -> None:
        self.assertEqual(decode_uint16(2205, divisor=10.0), 220.5)
        self.assertEqual(decode_uint16(1850, divisor=100.0), 18.5)
        self.assertEqual(decode_uint16(4050, divisor=1.0, as_int=True), 4050)
        self.assertIsNone(decode_uint16(0xFFFF, divisor=10.0))
        self.assertIsNone(decode_uint16(20000, divisor=1.0, max_value=15000))

    def test_decode_int16_signed_temperature_and_sentinels(self) -> None:
        self.assertEqual(decode_int16(525, divisor=10.0, min_value=-40.0, max_value=125.0), 52.5)
        # -5.5 °C in two's complement: 65536 - 55 = 65481 (0xFFC9)
        self.assertEqual(decode_int16(0xFFC9, divisor=10.0, min_value=-40.0, max_value=125.0), -5.5)
        self.assertIsNone(decode_int16(0xFFFF, divisor=10.0, min_value=-40.0, max_value=125.0))
        self.assertIsNone(decode_int16(0x7FFF, divisor=10.0, min_value=-40.0, max_value=125.0))
        self.assertIsNone(decode_int16(2000, divisor=10.0, min_value=-40.0, max_value=125.0))

    def test_decode_uint32_high_word_first_and_sentinel(self) -> None:
        # High=1, Low=0 -> 65536 / 100 = 655.36 kWh
        self.assertEqual(decode_uint32(0x0001, 0x0000), 655.36)
        # High=0x000F, Low=0x4240 -> 1000000 / 100 = 10000.00 kWh
        self.assertEqual(decode_uint32(0x000F, 0x4240), 10000.0)
        # Sentinel 0xFFFFFFFF -> None
        self.assertIsNone(decode_uint32(0xFFFF, 0xFFFF))

    def test_decode_full_synthetic_blocks(self) -> None:
        data = decode_blocks(
            SYNTHETIC_STATUS_REGS,
            SYNTHETIC_PV_REGS,
            SYNTHETIC_ENERGY_REGS,
        )

        # Grid, AC & Thermal
        self.assertEqual(data.grid_voltage, 220.5)
        self.assertEqual(data.grid_current, 18.5)
        self.assertEqual(data.frequency, 60.0)
        self.assertEqual(data.ac_power, 4050)
        self.assertEqual(data.inverter_temperature, 52.5)

        # PV MPPTs
        self.assertEqual(data.pv1_voltage, 200.0)
        self.assertEqual(data.pv1_current, 7.0)
        self.assertEqual(data.pv1_power, 1400)

        self.assertEqual(data.pv2_voltage, 201.5)
        self.assertEqual(data.pv2_current, 7.1)
        self.assertEqual(data.pv2_power, 1430)

        self.assertEqual(data.pv3_voltage, 199.0)
        self.assertEqual(data.pv3_current, 6.9)
        self.assertEqual(data.pv3_power, 1370)

        # DC sum of 3 MPPTs
        self.assertEqual(data.dc_power, 4200)

        # Energy accumulators
        self.assertEqual(data.energy_today, 20.0)
        self.assertEqual(data.energy_month, 655.36)
        self.assertEqual(data.energy_year, 10000.0)
        self.assertEqual(data.energy_lifetime, 25000.0)

        # Derived metrics
        self.assertEqual(data.conversion_efficiency, 96.4)
        self.assertEqual(data.rated_power_utilization, 40.5)
        self.assertEqual(data.mppt_imbalance, 4.2)

    def test_decode_handles_sentinel_values_gracefully(self) -> None:
        status = [0xFFFF] * BLOCK_STATUS.count
        pv = [0xFFFF] * BLOCK_PV.count
        energy = [0xFFFF] * BLOCK_ENERGY.count

        data = decode_blocks(status, pv, energy)
        self.assertIsNone(data.grid_voltage)
        self.assertIsNone(data.grid_current)
        self.assertIsNone(data.frequency)
        self.assertIsNone(data.ac_power)
        self.assertIsNone(data.dc_power)
        self.assertIsNone(data.energy_today)
        self.assertIsNone(data.energy_lifetime)
        self.assertIsNone(data.conversion_efficiency)
        self.assertIsNone(data.mppt_imbalance)

    def test_decode_rejects_absurd_values(self) -> None:
        status = list(SYNTHETIC_STATUS_REGS)
        status[0x49] = 60000  # 60 kW absurd for 10 kW inverter
        status[0x33] = 9500  # 95 Hz absurd
        data = decode_blocks(status, SYNTHETIC_PV_REGS, SYNTHETIC_ENERGY_REGS)
        self.assertIsNone(data.ac_power)
        self.assertIsNone(data.frequency)

    def test_decode_rejects_wrong_block_lengths(self) -> None:
        with self.assertRaises(SajR6DataError):
            decode_blocks([0] * 10, SYNTHETIC_PV_REGS, SYNTHETIC_ENERGY_REGS)
        with self.assertRaises(SajR6DataError):
            decode_blocks(SYNTHETIC_STATUS_REGS, [0] * 3, SYNTHETIC_ENERGY_REGS)
        with self.assertRaises(SajR6DataError):
            decode_blocks(SYNTHETIC_STATUS_REGS, SYNTHETIC_PV_REGS, [0] * 4)


if __name__ == "__main__":
    unittest.main()
