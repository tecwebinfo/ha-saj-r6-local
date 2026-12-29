"""Config flow for SAJ R6 Local integration."""

from __future__ import annotations

import logging
from typing import Any
import uuid

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_HOST, CONF_NAME
from homeassistant.core import callback

from . import async_get_local_ipv4_networks
from .const import (
    ALLOWED_SCAN_INTERVALS,
    CONF_DEVICE_ID,
    CONF_SCAN_INTERVAL,
    DEFAULT_NAME,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
)
from .reader import (
    SajR6ConnectionError,
    SajR6ModbusReader,
    SajR6ValidationError,
    validate_private_ipv4,
)
from .registers import SajR6DataError, SajR6ProtocolError

_LOGGER = logging.getLogger(__name__)


def _build_user_schema(
    default_name: str = DEFAULT_NAME,
    default_host: str = "",
    default_scan_interval: int = DEFAULT_SCAN_INTERVAL,
) -> vol.Schema:
    """Build schema for the initial user setup step."""
    return vol.Schema(
        {
            vol.Required(CONF_NAME, default=default_name): str,
            vol.Required(CONF_HOST, default=default_host): str,
            vol.Required(
                CONF_SCAN_INTERVAL,
                default=default_scan_interval,
            ): vol.In(list(ALLOWED_SCAN_INTERVALS)),
        }
    )


def _build_reconfigure_schema(
    default_host: str,
    default_scan_interval: int,
) -> vol.Schema:
    """Build schema for the reconfigure step (preserves device_id/entities)."""
    return vol.Schema(
        {
            vol.Required(CONF_HOST, default=default_host): str,
            vol.Required(
                CONF_SCAN_INTERVAL,
                default=default_scan_interval,
            ): vol.In(list(ALLOWED_SCAN_INTERVALS)),
        }
    )


class SajR6ConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for SAJ R6 Local."""

    VERSION = 1

    def _is_host_already_configured(
        self, host: str, *, exclude_entry_id: str | None = None
    ) -> bool:
        """Check whether another config entry already uses this IPv4 host."""
        for entry in self._async_current_entries():
            if exclude_entry_id and entry.entry_id == exclude_entry_id:
                continue
            if entry.data.get(CONF_HOST) == host:
                return True
        return False

    async def _async_validate_host_and_connect(
        self, raw_host: str
    ) -> tuple[str | None, str | None]:
        """Validate private/local-subnet IPv4 and test read-only Modbus TCP connectivity.

        Returns (validated_host, error_key).
        """
        local_networks = await async_get_local_ipv4_networks(self.hass)
        try:
            validated_host = validate_private_ipv4(
                raw_host, extra_allowed_networks=local_networks
            )
        except SajR6ValidationError:
            return None, "invalid_host"

        reader = SajR6ModbusReader(
            validated_host, extra_allowed_networks=local_networks
        )
        try:
            await reader.async_validate_connection()
        except SajR6ConnectionError:
            return None, "cannot_connect"
        except SajR6ProtocolError:
            return None, "invalid_response"
        except SajR6DataError:
            return None, "invalid_data"
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Unexpected error validating SAJ R6 inverter")
            return None, "unknown"

        return validated_host, None

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            name = str(user_input[CONF_NAME]).strip() or DEFAULT_NAME
            scan_interval = int(user_input[CONF_SCAN_INTERVAL])
            if scan_interval not in ALLOWED_SCAN_INTERVALS:
                scan_interval = DEFAULT_SCAN_INTERVAL

            local_networks = await async_get_local_ipv4_networks(self.hass)
            try:
                normalized_host = validate_private_ipv4(
                    user_input[CONF_HOST], extra_allowed_networks=local_networks
                )
            except SajR6ValidationError:
                errors["base"] = "invalid_host"
            else:
                if self._is_host_already_configured(normalized_host):
                    return self.async_abort(reason="already_configured")

                validated_host, error_key = await self._async_validate_host_and_connect(
                    normalized_host
                )
                if error_key is not None or validated_host is None:
                    errors["base"] = error_key or "unknown"
                else:
                    # Generate a permanent UUID independent of the IP address
                    device_id = uuid.uuid4().hex
                    await self.async_set_unique_id(device_id)
                    self._abort_if_unique_id_configured()

                    return self.async_create_entry(
                        title=name,
                        data={
                            CONF_NAME: name,
                            CONF_HOST: validated_host,
                            CONF_SCAN_INTERVAL: scan_interval,
                            CONF_DEVICE_ID: device_id,
                        },
                    )

        return self.async_show_form(
            step_id="user",
            data_schema=_build_user_schema(
                default_name=user_input.get(CONF_NAME, DEFAULT_NAME)
                if user_input
                else DEFAULT_NAME,
                default_host=user_input.get(CONF_HOST, "") if user_input else "",
                default_scan_interval=int(
                    user_input.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
                )
                if user_input
                else DEFAULT_SCAN_INTERVAL,
            ),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle reconfiguration of IP address without losing existing entities."""
        errors: dict[str, str] = {}
        reconf_entry = self._get_reconfigure_entry()
        current_host = str(reconf_entry.data.get(CONF_HOST, ""))
        current_interval = int(
            reconf_entry.options.get(
                CONF_SCAN_INTERVAL,
                reconf_entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
            )
        )

        if user_input is not None:
            scan_interval = int(user_input[CONF_SCAN_INTERVAL])
            if scan_interval not in ALLOWED_SCAN_INTERVALS:
                scan_interval = DEFAULT_SCAN_INTERVAL

            local_networks = await async_get_local_ipv4_networks(self.hass)
            try:
                normalized_host = validate_private_ipv4(
                    user_input[CONF_HOST], extra_allowed_networks=local_networks
                )
            except SajR6ValidationError:
                errors["base"] = "invalid_host"
            else:
                if self._is_host_already_configured(
                    normalized_host, exclude_entry_id=reconf_entry.entry_id
                ):
                    errors["base"] = "already_configured"
                else:
                    validated_host, error_key = (
                        await self._async_validate_host_and_connect(normalized_host)
                    )
                    if error_key is not None or validated_host is None:
                        errors["base"] = error_key or "unknown"
                    else:
                        return self.async_update_reload_and_abort(
                            reconf_entry,
                            data_updates={
                                CONF_HOST: validated_host,
                                CONF_SCAN_INTERVAL: scan_interval,
                            },
                        )

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=_build_reconfigure_schema(
                default_host=user_input.get(CONF_HOST, current_host)
                if user_input
                else current_host,
                default_scan_interval=int(
                    user_input.get(CONF_SCAN_INTERVAL, current_interval)
                )
                if user_input
                else current_interval,
            ),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> SajR6OptionsFlow:
        """Create the options flow."""
        return SajR6OptionsFlow(config_entry)


class SajR6OptionsFlow(OptionsFlow):
    """Handle options flow for SAJ R6 Local."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        """Initialize options flow."""
        self._config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage polling interval options."""
        if user_input is not None:
            scan_interval = int(user_input[CONF_SCAN_INTERVAL])
            if scan_interval not in ALLOWED_SCAN_INTERVALS:
                scan_interval = DEFAULT_SCAN_INTERVAL
            return self.async_create_entry(
                title="",
                data={CONF_SCAN_INTERVAL: scan_interval},
            )

        current_interval = int(
            self._config_entry.options.get(
                CONF_SCAN_INTERVAL,
                self._config_entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
            )
        )

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_SCAN_INTERVAL,
                        default=current_interval,
                    ): vol.In(list(ALLOWED_SCAN_INTERVALS)),
                }
            ),
        )
