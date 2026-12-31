"""Constants for the SAJ R6 Local integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "saj_r6_local"
NAME: Final = "SAJ R6 Local"
VERSION: Final = "1.1.1"

MANUFACTURER: Final = "SAJ"
MODEL: Final = "R6-10K-S3"
RATED_POWER_W: Final = 10000

# Fixed Modbus TCP transport parameters (strictly read-only)
MODBUS_PORT: Final = 502
MODBUS_UNIT_ID: Final = 1
MODBUS_PROTOCOL_ID: Final = 0
MODBUS_FUNCTION_READ_HOLDING: Final = 0x03
MODBUS_EXCEPTION_OFFSET: Final = 0x80
MODBUS_REQUEST_LENGTH: Final = 6
MODBUS_RESPONSE_HEADER_SIZE: Final = 9
MODBUS_MAX_RESPONSE_BYTES: Final = 256

MODBUS_TIMEOUT_SECONDS: Final = 12.0
MODBUS_BLOCK_DELAY_SECONDS: Final = 0.3
TRANSIENT_RETRY_DELAY_SECONDS: Final = 2.0

# Config & options keys
CONF_DEVICE_ID: Final = "device_id"
CONF_SCAN_INTERVAL: Final = "scan_interval"

DEFAULT_NAME: Final = "SAJ R6-10K-S3"
DEFAULT_SCAN_INTERVAL: Final = 60
ALLOWED_SCAN_INTERVALS: Final[tuple[int, ...]] = (30, 60, 120, 300)

# Private IPv4 networks permitted (RFC 1918)
ALLOWED_PRIVATE_NETWORKS: Final[tuple[str, ...]] = (
    "10.0.0.0/8",
    "172.16.0.0/12",
    "192.168.0.0/16",
)

# Sentinel values for unavailable Modbus registers
UINT16_SENTINEL: Final = 0xFFFF
INT16_SENTINEL: Final = 0x7FFF
UINT32_SENTINEL: Final = 0xFFFFFFFF

# Sanity bounds to prevent corrupt readings from polluting long-term statistics
MAX_AC_POWER_W: Final = 15000
MAX_PV_POWER_W: Final = 15000
MAX_VOLTAGE_V: Final = 1200.0
MAX_CURRENT_A: Final = 100.0
MIN_FREQUENCY_HZ: Final = 40.0
MAX_FREQUENCY_HZ: Final = 70.0
MIN_TEMPERATURE_C: Final = -40.0
MAX_TEMPERATURE_C: Final = 125.0
MAX_ENERGY_KWH: Final = 10_000_000.0
MIN_DERIVED_CALC_POWER_W: Final = 50

# Diagnostic redaction keys
REDACT_KEYS: Final[set[str]] = {
    "host",
    "device_id",
    "unique_id",
}
