"""Modbus register definitions, frame builders, and decoders for SAJ R6 Local.

This module enforces read-only operation at the protocol layer:
only Modbus Function Code 0x03 (Read Holding Registers) and the
pre-approved static register blocks are supported.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
import struct
from typing import Final

from .const import (
    INT16_SENTINEL,
    MAX_AC_POWER_W,
    MAX_CURRENT_A,
    MAX_ENERGY_KWH,
    MAX_FREQUENCY_HZ,
    MAX_PV_POWER_W,
    MAX_TEMPERATURE_C,
    MAX_VOLTAGE_V,
    MIN_DERIVED_CALC_POWER_W,
    MIN_FREQUENCY_HZ,
    MIN_TEMPERATURE_C,
    MODBUS_EXCEPTION_OFFSET,
    MODBUS_FUNCTION_READ_HOLDING,
    MODBUS_MAX_RESPONSE_BYTES,
    MODBUS_PROTOCOL_ID,
    MODBUS_REQUEST_LENGTH,
    MODBUS_RESPONSE_HEADER_SIZE,
    MODBUS_UNIT_ID,
    RATED_POWER_W,
    UINT16_SENTINEL,
    UINT32_SENTINEL,
)


class SajR6ProtocolError(Exception):
    """Raised when a Modbus TCP response is malformed or unexpected."""


class SajR6DataError(Exception):
    """Raised when register payloads cannot be decoded safely."""


@dataclass(frozen=True, slots=True)
class ModbusBlock:
    """Immutable definition of an approved read-only Modbus register block."""

    name: str
    start_address: int
    count: int
    transaction_id: int

    @property
    def byte_count(self) -> int:
        """Expected payload size in bytes."""
        return self.count * 2


# Fixed, auditable list of Modbus Holding Register blocks (Function Code 0x03 only).
BLOCK_STATUS: Final = ModbusBlock(
    name="status",
    start_address=0x4000,
    count=75,
    transaction_id=1,
)
BLOCK_PV: Final = ModbusBlock(
    name="pv",
    start_address=0x4071,
    count=9,
    transaction_id=2,
)
BLOCK_ENERGY: Final = ModbusBlock(
    name="energy",
    start_address=0x40BF,
    count=8,
    transaction_id=3,
)

MODBUS_BLOCKS: Final[tuple[ModbusBlock, ...]] = (
    BLOCK_STATUS,
    BLOCK_PV,
    BLOCK_ENERGY,
)

# Offsets within BLOCK_STATUS (base 0x4000)
OFFSET_INVERTER_TEMPERATURE: Final = 0x10  # 0x4010 (Int16 / 10, °C)
OFFSET_GRID_VOLTAGE: Final = 0x31  # 0x4031
OFFSET_GRID_CURRENT: Final = 0x32  # 0x4032
OFFSET_GRID_FREQUENCY: Final = 0x33  # 0x4033
OFFSET_AC_POWER: Final = 0x49  # 0x4049


@dataclass(frozen=True, slots=True)
class InverterData:
    """Decoded telemetry snapshot from a SAJ R6 inverter."""

    # Grid, AC output & thermal
    grid_voltage: float | None
    grid_current: float | None
    frequency: float | None
    ac_power: int | None
    inverter_temperature: float | None

    # PV MPPT 1
    pv1_voltage: float | None
    pv1_current: float | None
    pv1_power: int | None

    # PV MPPT 2
    pv2_voltage: float | None
    pv2_current: float | None
    pv2_power: int | None

    # PV MPPT 3
    pv3_voltage: float | None
    pv3_current: float | None
    pv3_power: int | None

    # Aggregated DC power
    dc_power: int | None

    # Energy accumulators (kWh)
    energy_today: float | None
    energy_month: float | None
    energy_year: float | None
    energy_lifetime: float | None

    # Derived metrics (computed only from validated registers)
    conversion_efficiency: float | None
    rated_power_utilization: float | None
    mppt_imbalance: float | None


def build_read_holding_frame(block: ModbusBlock) -> bytes:
    """Build a Modbus TCP Read Holding Registers (FC 0x03) request frame.

    Only approved blocks from MODBUS_BLOCKS are accepted.
    """
    if block not in MODBUS_BLOCKS:
        raise SajR6ProtocolError(
            f"Unapproved Modbus block requested: {block.name}"
        )

    return struct.pack(
        ">HHHBBHH",
        block.transaction_id,
        MODBUS_PROTOCOL_ID,
        MODBUS_REQUEST_LENGTH,
        MODBUS_UNIT_ID,
        MODBUS_FUNCTION_READ_HOLDING,
        block.start_address,
        block.count,
    )


def validate_response_header(header: bytes, block: ModbusBlock) -> None:
    """Strictly validate the 9-byte Modbus TCP response header."""
    if len(header) != MODBUS_RESPONSE_HEADER_SIZE:
        raise SajR6ProtocolError(
            f"Incomplete Modbus header for block '{block.name}': "
            f"expected {MODBUS_RESPONSE_HEADER_SIZE} bytes, got {len(header)}"
        )

    (
        transaction_id,
        protocol_id,
        length,
        unit_id,
        function_code,
        byte_count,
    ) = struct.unpack(">HHHBBB", header)

    if transaction_id != block.transaction_id:
        raise SajR6ProtocolError(
            f"Transaction ID mismatch for block '{block.name}': "
            f"expected {block.transaction_id}, got {transaction_id}"
        )

    if protocol_id != MODBUS_PROTOCOL_ID:
        raise SajR6ProtocolError(
            f"Invalid Protocol ID for block '{block.name}': "
            f"expected {MODBUS_PROTOCOL_ID}, got {protocol_id}"
        )

    if unit_id != MODBUS_UNIT_ID:
        raise SajR6ProtocolError(
            f"Unit ID mismatch for block '{block.name}': "
            f"expected {MODBUS_UNIT_ID}, got {unit_id}"
        )

    if function_code == (
        MODBUS_FUNCTION_READ_HOLDING | MODBUS_EXCEPTION_OFFSET
    ):
        raise SajR6ProtocolError(
            f"Modbus exception response for block '{block.name}': "
            f"exception code 0x{byte_count:02X}"
        )

    if function_code != MODBUS_FUNCTION_READ_HOLDING:
        raise SajR6ProtocolError(
            f"Unexpected Function Code for block '{block.name}': "
            f"expected 0x{MODBUS_FUNCTION_READ_HOLDING:02X}, got 0x{function_code:02X}"
        )

    expected_byte_count = block.byte_count
    expected_length = 3 + expected_byte_count

    if expected_byte_count > MODBUS_MAX_RESPONSE_BYTES or byte_count > MODBUS_MAX_RESPONSE_BYTES:
        raise SajR6ProtocolError(
            f"Response byte count exceeds safety limit for block '{block.name}': {byte_count}"
        )

    if length != expected_length:
        raise SajR6ProtocolError(
            f"Invalid MBAP length for block '{block.name}': "
            f"expected {expected_length}, got {length}"
        )

    if byte_count != expected_byte_count:
        raise SajR6ProtocolError(
            f"Invalid payload byte count for block '{block.name}': "
            f"expected {expected_byte_count}, got {byte_count}"
        )


def decode_uint16(
    raw: int,
    *,
    divisor: float = 1.0,
    min_value: float = 0.0,
    max_value: float | None = None,
    as_int: bool = False,
) -> int | float | None:
    """Decode a single UInt16 register with sentinel and range validation."""
    if raw < 0 or raw > UINT16_SENTINEL:
        return None
    if raw == UINT16_SENTINEL:
        return None

    value = raw / divisor
    if value < min_value:
        return None
    if max_value is not None and value > max_value:
        return None

    if as_int:
        return int(raw)
    return round(value, 2)


def decode_int16(
    raw: int,
    *,
    divisor: float = 1.0,
    min_value: float | None = None,
    max_value: float | None = None,
) -> float | None:
    """Decode a signed 16-bit two's-complement register with sentinel and range checks."""
    if raw < 0 or raw > UINT16_SENTINEL:
        return None
    if raw in (UINT16_SENTINEL, INT16_SENTINEL):
        return None

    signed = raw - 0x10000 if raw >= 0x8000 else raw
    value = signed / divisor
    if min_value is not None and value < min_value:
        return None
    if max_value is not None and value > max_value:
        return None
    return round(value, 2)


def decode_uint32(
    high: int,
    low: int,
    *,
    divisor: float = 100.0,
    max_value: float = MAX_ENERGY_KWH,
) -> float | None:
    """Decode a Big-Endian High-Word-First UInt32 value with sentinel check."""
    if (
        high < 0
        or low < 0
        or high > UINT16_SENTINEL
        or low > UINT16_SENTINEL
    ):
        return None

    combined = (high << 16) | low
    if combined == UINT32_SENTINEL:
        return None

    value = round(combined / divisor, 2)
    if value < 0 or value > max_value:
        return None
    return value


def decode_blocks(
    status: Sequence[int],
    pv: Sequence[int],
    energy: Sequence[int],
) -> InverterData:
    """Decode the three validated Modbus register blocks into InverterData."""
    if len(status) != BLOCK_STATUS.count:
        raise SajR6DataError(
            f"Invalid status block length: expected {BLOCK_STATUS.count}, got {len(status)}"
        )
    if len(pv) != BLOCK_PV.count:
        raise SajR6DataError(
            f"Invalid PV block length: expected {BLOCK_PV.count}, got {len(pv)}"
        )
    if len(energy) != BLOCK_ENERGY.count:
        raise SajR6DataError(
            f"Invalid energy block length: expected {BLOCK_ENERGY.count}, got {len(energy)}"
        )

    # Grid & AC output
    grid_voltage = decode_uint16(
        status[OFFSET_GRID_VOLTAGE],
        divisor=10.0,
        min_value=0.0,
        max_value=MAX_VOLTAGE_V,
    )
    grid_current = decode_uint16(
        status[OFFSET_GRID_CURRENT],
        divisor=100.0,
        min_value=0.0,
        max_value=MAX_CURRENT_A,
    )
    raw_freq = status[OFFSET_GRID_FREQUENCY]
    if raw_freq == 0:
        # When inverter is in standby/grid disconnected, frequency can read 0.00 Hz
        frequency: float | None = 0.0
    else:
        frequency = decode_uint16(
            raw_freq,
            divisor=100.0,
            min_value=MIN_FREQUENCY_HZ,
            max_value=MAX_FREQUENCY_HZ,
        )

    ac_power_val = decode_uint16(
        status[OFFSET_AC_POWER],
        divisor=1.0,
        min_value=0.0,
        max_value=MAX_AC_POWER_W,
        as_int=True,
    )
    ac_power: int | None = int(ac_power_val) if ac_power_val is not None else None

    inverter_temperature = decode_int16(
        status[OFFSET_INVERTER_TEMPERATURE],
        divisor=10.0,
        min_value=MIN_TEMPERATURE_C,
        max_value=MAX_TEMPERATURE_C,
    )

    # PV MPPT inputs (3 channels, 3 registers each)
    pv_voltages: list[float | None] = []
    pv_currents: list[float | None] = []
    pv_powers: list[int | None] = []

    for index in range(3):
        offset = index * 3
        pv_voltages.append(
            decode_uint16(
                pv[offset],
                divisor=10.0,
                min_value=0.0,
                max_value=MAX_VOLTAGE_V,
            )
        )
        pv_currents.append(
            decode_uint16(
                pv[offset + 1],
                divisor=100.0,
                min_value=0.0,
                max_value=MAX_CURRENT_A,
            )
        )
        p_val = decode_uint16(
            pv[offset + 2],
            divisor=1.0,
            min_value=0.0,
            max_value=MAX_PV_POWER_W,
            as_int=True,
        )
        pv_powers.append(int(p_val) if p_val is not None else None)

    if all(p is not None for p in pv_powers):
        dc_power: int | None = sum(p for p in pv_powers if p is not None)
    else:
        dc_power = None

    # Energy accumulators (UInt32 High Word / Low Word, divisor 100 -> kWh)
    energy_today = decode_uint32(energy[0], energy[1], divisor=100.0)
    energy_month = decode_uint32(energy[2], energy[3], divisor=100.0)
    energy_year = decode_uint32(energy[4], energy[5], divisor=100.0)
    energy_lifetime = decode_uint32(energy[6], energy[7], divisor=100.0)

    # Derived metrics
    conversion_efficiency: float | None = None
    if (
        ac_power is not None
        and dc_power is not None
        and dc_power >= MIN_DERIVED_CALC_POWER_W
    ):
        eff = round((ac_power / dc_power) * 100.0, 1)
        if 0.0 <= eff <= 100.0:
            conversion_efficiency = eff

    rated_power_utilization: float | None = None
    if ac_power is not None:
        util = round((ac_power / RATED_POWER_W) * 100.0, 1)
        if 0.0 <= util <= 150.0:
            rated_power_utilization = util

    mppt_imbalance: float | None = None
    if all(p is not None for p in pv_powers):
        valid_powers = [p for p in pv_powers if p is not None]
        max_pv = max(valid_powers)
        min_pv = min(valid_powers)
        if max_pv >= MIN_DERIVED_CALC_POWER_W:
            mppt_imbalance = round(((max_pv - min_pv) / max_pv) * 100.0, 1)

    return InverterData(
        grid_voltage=float(grid_voltage) if grid_voltage is not None else None,
        grid_current=float(grid_current) if grid_current is not None else None,
        frequency=float(frequency) if frequency is not None else None,
        ac_power=ac_power,
        inverter_temperature=inverter_temperature,
        pv1_voltage=float(pv_voltages[0]) if pv_voltages[0] is not None else None,
        pv1_current=float(pv_currents[0]) if pv_currents[0] is not None else None,
        pv1_power=pv_powers[0],
        pv2_voltage=float(pv_voltages[1]) if pv_voltages[1] is not None else None,
        pv2_current=float(pv_currents[1]) if pv_currents[1] is not None else None,
        pv2_power=pv_powers[1],
        pv3_voltage=float(pv_voltages[2]) if pv_voltages[2] is not None else None,
        pv3_current=float(pv_currents[2]) if pv_currents[2] is not None else None,
        pv3_power=pv_powers[2],
        dc_power=dc_power,
        energy_today=energy_today,
        energy_month=energy_month,
        energy_year=energy_year,
        energy_lifetime=energy_lifetime,
        conversion_efficiency=conversion_efficiency,
        rated_power_utilization=rated_power_utilization,
        mppt_imbalance=mppt_imbalance,
    )
