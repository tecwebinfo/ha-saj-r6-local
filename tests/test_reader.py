"""Tests for the asynchronous read-only Modbus TCP reader."""

from __future__ import annotations

import asyncio
import struct
import unittest
from unittest.mock import patch

from custom_components.saj_r6_local.reader import (
    SajR6ConnectionError,
    SajR6ModbusReader,
)
from custom_components.saj_r6_local.registers import (
    BLOCK_STATUS,
    SajR6ProtocolError,
)
from tests.fixtures.synthetic_frames import (
    SYNTHETIC_STATUS_REGS,
    build_all_synthetic_responses,
    build_valid_modbus_response,
)


class _FakeStreamReader:
    """In-memory StreamReader stub for Modbus TCP tests."""

    def __init__(self, data: bytes) -> None:
        self._buf = bytearray(data)

    async def readexactly(self, n: int) -> bytes:
        if len(self._buf) < n:
            partial = bytes(self._buf)
            self._buf.clear()
            raise asyncio.IncompleteReadError(partial, n)
        out = bytes(self._buf[:n])
        del self._buf[:n]
        return out


class _FakeStreamWriter:
    """In-memory StreamWriter stub recording transmitted bytes."""

    def __init__(self, sent_frames: list[bytes]) -> None:
        self._sent_frames = sent_frames
        self.closed = False

    def write(self, data: bytes) -> None:
        self._sent_frames.append(bytes(data))

    async def drain(self) -> None:
        return None

    def close(self) -> None:
        self.closed = True

    async def wait_closed(self) -> None:
        return None


class TestSajR6ModbusReader(unittest.IsolatedAsyncioTestCase):
    """Test protocol handling, errors, timeouts, and exact byte-for-byte frames."""

    async def test_reads_three_blocks_and_emits_exact_frames(self) -> None:
        responses = build_all_synthetic_responses()
        sent_frames: list[bytes] = []
        call_index = 0

        async def fake_open_connection(host: str, port: int):
            nonlocal call_index
            self.assertEqual(host, "192.168.100.10")
            self.assertEqual(port, 502)
            call_index += 1
            return (
                _FakeStreamReader(responses[call_index]),
                _FakeStreamWriter(sent_frames),
            )

        reader = SajR6ModbusReader("192.168.100.10", timeout=5.0, block_delay=0.0)
        with patch("asyncio.open_connection", side_effect=fake_open_connection):
            data = await reader.async_read()

        # Verify exact byte-for-byte Modbus TCP frames (Function Code 03 only)
        expected_hex = [
            "00010000000601034000004b",
            "000200000006010340710009",
            "000300000006010340bf0008",
        ]
        self.assertEqual([frame.hex() for frame in sent_frames], expected_hex)
        for frame in sent_frames:
            # Byte 7 is always Function Code in Modbus TCP MBAP+PDU
            self.assertEqual(frame[7], 0x03)

        self.assertEqual(data.ac_power, 4050)
        self.assertEqual(data.dc_power, 4200)
        self.assertEqual(data.energy_lifetime, 25000.0)

    async def test_incomplete_response_raises_protocol_error(self) -> None:
        sent_frames: list[bytes] = []

        async def fake_open_connection(host: str, port: int):
            return _FakeStreamReader(b"\x00\x01\x00\x00"), _FakeStreamWriter(sent_frames)

        reader = SajR6ModbusReader("10.0.0.5", timeout=2.0, block_delay=0.0)
        with patch("asyncio.open_connection", side_effect=fake_open_connection):
            with self.assertRaises(SajR6ProtocolError):
                await reader.async_read()

    async def test_wrong_transaction_id_raises_protocol_error(self) -> None:
        bad_resp = build_valid_modbus_response(
            BLOCK_STATUS, SYNTHETIC_STATUS_REGS, transaction_id=99
        )
        sent_frames: list[bytes] = []

        async def fake_open_connection(host: str, port: int):
            return _FakeStreamReader(bad_resp), _FakeStreamWriter(sent_frames)

        reader = SajR6ModbusReader("10.0.0.5", timeout=2.0, block_delay=0.0)
        with patch("asyncio.open_connection", side_effect=fake_open_connection):
            with self.assertRaises(SajR6ProtocolError):
                await reader.async_read()

    async def test_wrong_function_code_raises_protocol_error(self) -> None:
        bad_resp = build_valid_modbus_response(
            BLOCK_STATUS, SYNTHETIC_STATUS_REGS, function_code=0x06
        )
        sent_frames: list[bytes] = []

        async def fake_open_connection(host: str, port: int):
            return _FakeStreamReader(bad_resp), _FakeStreamWriter(sent_frames)

        reader = SajR6ModbusReader("10.0.0.5", timeout=2.0, block_delay=0.0)
        with patch("asyncio.open_connection", side_effect=fake_open_connection):
            with self.assertRaises(SajR6ProtocolError):
                await reader.async_read()

    async def test_modbus_exception_code_raises_protocol_error(self) -> None:
        # Exception response for FC 03 is 0x83 + exception code 0x02 (Illegal Data Address)
        exc_packet = struct.pack(">HHHBBB", 1, 0, 3, 1, 0x83, 0x02)
        sent_frames: list[bytes] = []

        async def fake_open_connection(host: str, port: int):
            return _FakeStreamReader(exc_packet), _FakeStreamWriter(sent_frames)

        reader = SajR6ModbusReader("10.0.0.5", timeout=2.0, block_delay=0.0)
        with patch("asyncio.open_connection", side_effect=fake_open_connection):
            with self.assertRaises(SajR6ProtocolError):
                await reader.async_read()

    async def test_invalid_length_raises_protocol_error(self) -> None:
        bad_resp = build_valid_modbus_response(
            BLOCK_STATUS, SYNTHETIC_STATUS_REGS, length_override=200
        )
        sent_frames: list[bytes] = []

        async def fake_open_connection(host: str, port: int):
            return _FakeStreamReader(bad_resp), _FakeStreamWriter(sent_frames)

        reader = SajR6ModbusReader("10.0.0.5", timeout=2.0, block_delay=0.0)
        with patch("asyncio.open_connection", side_effect=fake_open_connection):
            with self.assertRaises(SajR6ProtocolError):
                await reader.async_read()

    async def test_timeout_raises_connection_error(self) -> None:
        async def slow_open_connection(host: str, port: int):
            await asyncio.sleep(5)

        reader = SajR6ModbusReader("10.0.0.5", timeout=0.05, block_delay=0.0)
        with patch("asyncio.open_connection", side_effect=slow_open_connection):
            with self.assertRaises(SajR6ConnectionError):
                await reader.async_read()

    async def test_connection_refused_raises_connection_error(self) -> None:
        async def refused(host: str, port: int):
            raise ConnectionRefusedError("Connection refused")

        reader = SajR6ModbusReader("10.0.0.5", timeout=2.0, block_delay=0.0)
        with patch("asyncio.open_connection", side_effect=refused):
            with self.assertRaises(SajR6ConnectionError):
                await reader.async_read()


if __name__ == "__main__":
    unittest.main()
