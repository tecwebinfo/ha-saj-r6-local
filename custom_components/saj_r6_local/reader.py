"""Read-only asynchronous Modbus TCP client for SAJ R6 inverters."""

from __future__ import annotations

import asyncio
from collections.abc import Sequence
from ipaddress import AddressValueError, IPv4Address, IPv4Network
import struct
from typing import Final

from .const import (
    ALLOWED_PRIVATE_NETWORKS,
    MODBUS_BLOCK_DELAY_SECONDS,
    MODBUS_PORT,
    MODBUS_RESPONSE_HEADER_SIZE,
    MODBUS_TIMEOUT_SECONDS,
)
from .registers import (
    InverterData,
    MODBUS_BLOCKS,
    ModbusBlock,
    SajR6DataError,
    SajR6ProtocolError,
    build_read_holding_frame,
    decode_blocks,
    validate_response_header,
)

PRIVATE_NETWORKS: Final[tuple[IPv4Network, ...]] = tuple(
    IPv4Network(cidr) for cidr in ALLOWED_PRIVATE_NETWORKS
)


class SajR6Error(Exception):
    """Base error for SAJ R6 Local reader."""


class SajR6ValidationError(SajR6Error):
    """Raised when the configured host address is invalid or not private IPv4."""


class SajR6ConnectionError(SajR6Error):
    """Raised when TCP communication with the inverter fails or times out."""


def validate_private_ipv4(
    host: str,
    *,
    extra_allowed_networks: Sequence[IPv4Network] = (),
) -> str:
    """Validate that host is a strict RFC 1918 private IPv4 or on a local HA subnet.

    Rejects public IPs outside local HA subnets, loopback, link-local,
    multicast, IPv6, URLs, embedded ports, CIDR notation, and DNS hostnames.
    """
    if not isinstance(host, str):
        raise SajR6ValidationError("Host must be a string")

    cleaned = host.strip()
    if not cleaned:
        raise SajR6ValidationError("Host cannot be empty")

    # Reject URL schemes, paths, embedded ports, or whitespace
    if any(ch in cleaned for ch in (":", "/", "\\", "@", "?", "#", " ", "\t", "\n", "\r")):
        raise SajR6ValidationError("Host must be a bare IPv4 address without port or URL")

    try:
        ip = IPv4Address(cleaned)
    except AddressValueError as err:
        raise SajR6ValidationError(f"Invalid IPv4 address: {cleaned!r}") from err

    if (
        ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_unspecified
        or ip.is_reserved
    ):
        raise SajR6ValidationError("Non-routable special IPv4 address is not allowed")

    # Filter extra_allowed_networks defensively (never allow overly broad prefixes like /0)
    safe_extra = tuple(
        net for net in extra_allowed_networks if isinstance(net, IPv4Network) and net.prefixlen >= 8
    )

    if not any(ip in network for network in (*PRIVATE_NETWORKS, *safe_extra)):
        raise SajR6ValidationError(
            "Only RFC 1918 private IPv4 addresses or addresses on a local Home Assistant subnet are allowed"
        )

    return str(ip)


class SajR6ModbusReader:
    """Strictly read-only Modbus TCP reader for SAJ R6 inverters.

    - Fixed TCP port 502 and Unit ID 1.
    - Exclusively uses Function Code 0x03 (Read Holding Registers).
    - Reads only the static, audited register blocks defined in MODBUS_BLOCKS.
    - Serializes concurrent requests using an internal asyncio.Lock.
    """

    def __init__(
        self,
        host: str,
        *,
        timeout: float = MODBUS_TIMEOUT_SECONDS,
        block_delay: float = MODBUS_BLOCK_DELAY_SECONDS,
        extra_allowed_networks: Sequence[IPv4Network] = (),
    ) -> None:
        """Initialize the reader with a validated private or local-subnet IPv4 host."""
        self._host = validate_private_ipv4(
            host, extra_allowed_networks=extra_allowed_networks
        )
        self._timeout = timeout
        self._block_delay = block_delay
        self._lock = asyncio.Lock()

    @property
    def host(self) -> str:
        """Return the validated private IPv4 address."""
        return self._host

    async def _read_single_block(self, block: ModbusBlock) -> tuple[int, ...]:
        """Open a TCP connection, read one approved block, and close cleanly."""
        try:
            reader, writer = await asyncio.open_connection(self._host, MODBUS_PORT)
        except (OSError, TimeoutError) as err:
            raise SajR6ConnectionError(
                f"Failed to connect to inverter on port {MODBUS_PORT}"
            ) from err

        try:
            frame = build_read_holding_frame(block)
            writer.write(frame)
            await writer.drain()

            header = await reader.readexactly(MODBUS_RESPONSE_HEADER_SIZE)
            validate_response_header(header, block)

            payload = await reader.readexactly(block.byte_count)
            return struct.unpack(f">{block.count}H", payload)
        except (SajR6ProtocolError, SajR6DataError):
            raise
        except asyncio.IncompleteReadError as err:
            raise SajR6ProtocolError(
                f"Incomplete Modbus response for block '{block.name}'"
            ) from err
        except (OSError, TimeoutError) as err:
            raise SajR6ConnectionError(
                f"Communication error while reading block '{block.name}'"
            ) from err
        finally:
            writer.close()
            try:
                await writer.wait_closed()
            except OSError:
                pass

    async def async_read(self) -> InverterData:
        """Read all approved Modbus blocks sequentially and return decoded data."""
        async with self._lock:
            raw_blocks: list[tuple[int, ...]] = []
            try:
                async with asyncio.timeout(self._timeout):
                    for index, block in enumerate(MODBUS_BLOCKS):
                        registers = await self._read_single_block(block)
                        raw_blocks.append(registers)
                        if index < len(MODBUS_BLOCKS) - 1 and self._block_delay > 0:
                            await asyncio.sleep(self._block_delay)
            except TimeoutError as err:
                raise SajR6ConnectionError(
                    f"Timed out after {self._timeout:.1f}s reading inverter"
                ) from err

            return decode_blocks(raw_blocks[0], raw_blocks[1], raw_blocks[2])

    async def async_validate_connection(self) -> InverterData:
        """Validate connectivity, protocol framing, and register coherence."""
        data = await self.async_read()

        # Verify at least basic telemetry registers decoded without being all None
        core_values = (
            data.grid_voltage,
            data.frequency,
            data.ac_power,
            data.energy_lifetime,
        )
        if all(value is None for value in core_values):
            raise SajR6DataError(
                "Inverter responded but core telemetry registers were all invalid/sentinel"
            )
        return data
