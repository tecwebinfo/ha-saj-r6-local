"""DataUpdateCoordinator for SAJ R6 Local."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
import logging
from typing import TYPE_CHECKING

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import DOMAIN, TRANSIENT_RETRY_DELAY_SECONDS
from .reader import SajR6ConnectionError, SajR6ModbusReader
from .registers import InverterData, SajR6DataError, SajR6ProtocolError

if TYPE_CHECKING:
    from . import SajR6ConfigEntry

_LOGGER = logging.getLogger(__name__)


class SajR6DataUpdateCoordinator(DataUpdateCoordinator[InverterData]):
    """Coordinate read-only Modbus polling for a SAJ R6 inverter."""

    config_entry: SajR6ConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: SajR6ConfigEntry,
        reader: SajR6ModbusReader,
        scan_interval: int,
        *,
        retry_delay: float = TRANSIENT_RETRY_DELAY_SECONDS,
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=config_entry,
            name=f"{DOMAIN}_{config_entry.entry_id}",
            update_interval=timedelta(seconds=scan_interval),
        )
        self.reader = reader
        self._retry_delay = retry_delay
        self.last_successful_update: datetime | None = None
        self._unavailable_logged = False
        self._last_valid_lifetime_kwh: float | None = None

    async def _async_read_with_transient_retry(self) -> InverterData:
        """Read inverter data, performing one quick retry on daytime transient drops.

        SAJ Wi-Fi modules periodically pause Modbus TCP briefly while uploading to the
        cloud. Retrying once only when the inverter was already online avoids false
        60-second unavailable blips while keeping nighttime offline polling quiet.
        """
        try:
            return await self.reader.async_read()
        except (SajR6ConnectionError, SajR6ProtocolError) as err:
            if not self.last_update_success:
                raise
            _LOGGER.debug(
                "Transient SAJ R6 read error while online (%s); retrying once in %.1fs",
                err,
                self._retry_delay,
            )
            if self._retry_delay > 0:
                await asyncio.sleep(self._retry_delay)
            return await self.reader.async_read()

    async def _async_update_data(self) -> InverterData:
        """Fetch latest telemetry from the inverter.

        Never converts communication failures into zero generation.
        Suppresses repeated error log storms when the inverter sleeps at night.
        """
        try:
            data = await self._async_read_with_transient_retry()
        except SajR6ConnectionError as err:
            if not self._unavailable_logged:
                _LOGGER.info(
                    "SAJ R6 inverter is currently unreachable (%s). "
                    "This is normal at night when solar generation is absent",
                    err,
                )
                self._unavailable_logged = True
            else:
                _LOGGER.debug("SAJ R6 inverter still unreachable: %s", err)
            raise UpdateFailed(f"Inverter unreachable: {err}") from err
        except (SajR6ProtocolError, SajR6DataError) as err:
            if not self._unavailable_logged:
                _LOGGER.warning("Invalid response from SAJ R6 inverter: %s", err)
                self._unavailable_logged = True
            else:
                _LOGGER.debug("Repeated invalid response from SAJ R6 inverter: %s", err)
            raise UpdateFailed(f"Invalid inverter response: {err}") from err

        # Protect lifetime energy statistics against sudden anomalous downward jumps
        if data.energy_lifetime is not None:
            if (
                self._last_valid_lifetime_kwh is not None
                and data.energy_lifetime < self._last_valid_lifetime_kwh - 0.1
            ):
                _LOGGER.warning(
                    "Ignoring anomalous lifetime energy regression (%.2f kWh < %.2f kWh)",
                    data.energy_lifetime,
                    self._last_valid_lifetime_kwh,
                )
                data = InverterData(
                    grid_voltage=data.grid_voltage,
                    grid_current=data.grid_current,
                    frequency=data.frequency,
                    ac_power=data.ac_power,
                    inverter_temperature=data.inverter_temperature,
                    pv1_voltage=data.pv1_voltage,
                    pv1_current=data.pv1_current,
                    pv1_power=data.pv1_power,
                    pv2_voltage=data.pv2_voltage,
                    pv2_current=data.pv2_current,
                    pv2_power=data.pv2_power,
                    pv3_voltage=data.pv3_voltage,
                    pv3_current=data.pv3_current,
                    pv3_power=data.pv3_power,
                    dc_power=data.dc_power,
                    energy_today=data.energy_today,
                    energy_month=data.energy_month,
                    energy_year=data.energy_year,
                    energy_lifetime=self._last_valid_lifetime_kwh,
                    conversion_efficiency=data.conversion_efficiency,
                    rated_power_utilization=data.rated_power_utilization,
                    mppt_imbalance=data.mppt_imbalance,
                )
            else:
                self._last_valid_lifetime_kwh = data.energy_lifetime

        if self._unavailable_logged:
            _LOGGER.info("Communication with SAJ R6 inverter restored")
            self._unavailable_logged = False

        self.last_successful_update = dt_util.utcnow()
        return data
