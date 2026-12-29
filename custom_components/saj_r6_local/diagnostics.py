"""Diagnostics support for SAJ R6 Local with sensitive data redaction."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from . import SajR6ConfigEntry
from .const import MODEL, REDACT_KEYS, VERSION


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: SajR6ConfigEntry
) -> dict[str, Any]:
    """Return redacted diagnostics for a config entry."""
    coordinator = entry.runtime_data.coordinator
    data_snapshot = (
        asdict(coordinator.data) if coordinator.data is not None else None
    )

    return {
        "integration": {
            "version": VERSION,
            "model": MODEL,
            "read_only": True,
        },
        "entry": {
            "title": entry.title,
            "data": async_redact_data(dict(entry.data), REDACT_KEYS),
            "options": async_redact_data(dict(entry.options), REDACT_KEYS),
        },
        "coordinator": {
            "last_update_success": coordinator.last_update_success,
            "last_successful_update": (
                coordinator.last_successful_update.isoformat()
                if coordinator.last_successful_update
                else None
            ),
            "update_interval_seconds": (
                int(coordinator.update_interval.total_seconds())
                if coordinator.update_interval
                else None
            ),
        },
        "latest_data": data_snapshot,
    }
