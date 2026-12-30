"""Synthetic Modbus register fixtures for SAJ R6 Local unit tests.

All values in this module are synthetic and do not represent any real installation.
"""

from __future__ import annotations

import struct

from custom_components.saj_r6_local.registers import (
    BLOCK_ENERGY,
    BLOCK_PV,
    BLOCK_STATUS,
    ModbusBlock,
)

# Synthetic daylight generation registers (completely fictional)
SYNTHETIC_STATUS_REGS: list[int] = [0] * BLOCK_STATUS.count
SYNTHETIC_STATUS_REGS[0x10] = 525  # 52.5 °C inverter temperature
SYNTHETIC_STATUS_REGS[0x31] = 2205  # 220.5 V
SYNTHETIC_STATUS_REGS[0x32] = 1850  # 18.50 A
SYNTHETIC_STATUS_REGS[0x33] = 6000  # 60.00 Hz
SYNTHETIC_STATUS_REGS[0x49] = 4050  # 4050 W AC

SYNTHETIC_PV_REGS: tuple[int, ...] = (
    # PV1: 200.0 V, 7.00 A, 1400 W
    2000, 700, 1400,
    # PV2: 201.5 V, 7.10 A, 1430 W
    2015, 710, 1430,
    # PV3: 199.0 V, 6.90 A, 1370 W
    1990, 690, 1370,
)
# Expected DC power = 1400 + 1430 + 1370 = 4200 W
# Expected efficiency = 4050 / 4200 * 100 = 96.4 %
# Expected rated utilization = 4050 / 10000 * 100 = 40.5 %
# Expected MPPT imbalance = (1430 - 1370) / 1430 * 100 = 4.2 %

# Synthetic energy registers (High Word / Low Word, divisor 100 -> kWh)
# Today:    0x0000_07D0 = 2000    -> 20.00 kWh
# Month:    0x0001_0000 = 65536   -> 655.36 kWh
# Year:     0x000F_4240 = 1000000 -> 10000.00 kWh
# Lifetime: 0x0026_25A0 = 2500000 -> 25000.00 kWh
SYNTHETIC_ENERGY_REGS: tuple[int, ...] = (
    0x0000, 0x07D0,
    0x0001, 0x0000,
    0x000F, 0x4240,
    0x0026, 0x25A0,
)


def build_valid_modbus_response(
    block: ModbusBlock,
    registers: tuple[int, ...] | list[int],
    *,
    transaction_id: int | None = None,
    protocol_id: int = 0,
    unit_id: int = 1,
    function_code: int = 3,
    length_override: int | None = None,
    byte_count_override: int | None = None,
) -> bytes:
    """Build a synthetic Modbus TCP response packet for tests."""
    payload = struct.pack(f">{len(registers)}H", *registers)
    byte_count = (
        byte_count_override if byte_count_override is not None else len(payload)
    )
    length = length_override if length_override is not None else (3 + byte_count)
    tid = transaction_id if transaction_id is not None else block.transaction_id
    header = struct.pack(
        ">HHHBBB",
        tid,
        protocol_id,
        length,
        unit_id,
        function_code,
        byte_count,
    )
    return header + payload


def build_all_synthetic_responses() -> dict[int, bytes]:
    """Return a mapping of transaction_id -> full valid Modbus TCP response."""
    return {
        BLOCK_STATUS.transaction_id: build_valid_modbus_response(
            BLOCK_STATUS, SYNTHETIC_STATUS_REGS
        ),
        BLOCK_PV.transaction_id: build_valid_modbus_response(
            BLOCK_PV, SYNTHETIC_PV_REGS
        ),
        BLOCK_ENERGY.transaction_id: build_valid_modbus_response(
            BLOCK_ENERGY, SYNTHETIC_ENERGY_REGS
        ),
    }
