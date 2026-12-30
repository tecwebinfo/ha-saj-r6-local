"""Lightweight Home Assistant stubs for running unit tests without installing HA.

Installed into sys.modules ONLY when real `homeassistant` is not present.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import StrEnum
import sys
import types
from typing import Any, Generic, TypeVar

T = TypeVar("T")


def install_ha_stubs_if_needed() -> None:
    """Install minimal Home Assistant and voluptuous stubs if not installed."""
    if "homeassistant" in sys.modules:
        return

    # --- voluptuous stub ---
    if "voluptuous" not in sys.modules:
        vol_mod = types.ModuleType("voluptuous")

        class _Marker:
            def __init__(self, key: str, default: Any = None) -> None:
                self.schema = key
                self.default = default

            def __hash__(self) -> int:
                return hash(self.schema)

            def __eq__(self, other: object) -> bool:
                return isinstance(other, _Marker) and self.schema == other.schema

        class _In:
            def __init__(self, container: Any) -> None:
                self.container = container

        class _Schema:
            def __init__(self, schema: dict[Any, Any]) -> None:
                self.schema = schema

            def __call__(self, data: dict[str, Any]) -> dict[str, Any]:
                return data

        vol_mod.Required = _Marker  # type: ignore[attr-defined]
        vol_mod.Optional = _Marker  # type: ignore[attr-defined]
        vol_mod.In = _In  # type: ignore[attr-defined]
        vol_mod.Schema = _Schema  # type: ignore[attr-defined]
        sys.modules["voluptuous"] = vol_mod

    # --- homeassistant package tree ---
    ha = types.ModuleType("homeassistant")
    sys.modules["homeassistant"] = ha

    # homeassistant.const
    const = types.ModuleType("homeassistant.const")
    const.CONF_HOST = "host"  # type: ignore[attr-defined]
    const.CONF_NAME = "name"  # type: ignore[attr-defined]
    const.PERCENTAGE = "%"  # type: ignore[attr-defined]

    class Platform(StrEnum):
        SENSOR = "sensor"
        BINARY_SENSOR = "binary_sensor"

    class EntityCategory(StrEnum):
        CONFIG = "config"
        DIAGNOSTIC = "diagnostic"

    class UnitOfPower(StrEnum):
        WATT = "W"

    class UnitOfEnergy(StrEnum):
        KILO_WATT_HOUR = "kWh"

    class UnitOfElectricPotential(StrEnum):
        VOLT = "V"

    class UnitOfElectricCurrent(StrEnum):
        AMPERE = "A"

    class UnitOfFrequency(StrEnum):
        HERTZ = "Hz"

    class UnitOfTemperature(StrEnum):
        CELSIUS = "°C"

    const.Platform = Platform  # type: ignore[attr-defined]
    const.EntityCategory = EntityCategory  # type: ignore[attr-defined]
    const.UnitOfPower = UnitOfPower  # type: ignore[attr-defined]
    const.UnitOfEnergy = UnitOfEnergy  # type: ignore[attr-defined]
    const.UnitOfElectricPotential = UnitOfElectricPotential  # type: ignore[attr-defined]
    const.UnitOfElectricCurrent = UnitOfElectricCurrent  # type: ignore[attr-defined]
    const.UnitOfFrequency = UnitOfFrequency  # type: ignore[attr-defined]
    const.UnitOfTemperature = UnitOfTemperature  # type: ignore[attr-defined]
    sys.modules["homeassistant.const"] = const

    # homeassistant.exceptions
    exc = types.ModuleType("homeassistant.exceptions")

    class ConfigEntryNotReady(Exception):
        pass

    exc.ConfigEntryNotReady = ConfigEntryNotReady  # type: ignore[attr-defined]
    sys.modules["homeassistant.exceptions"] = exc

    # homeassistant.util.dt
    util_mod = types.ModuleType("homeassistant.util")
    dt_mod = types.ModuleType("homeassistant.util.dt")
    dt_mod.utcnow = lambda: datetime.now(timezone.utc)  # type: ignore[attr-defined]
    util_mod.dt = dt_mod  # type: ignore[attr-defined]
    sys.modules["homeassistant.util"] = util_mod
    sys.modules["homeassistant.util.dt"] = dt_mod

    # homeassistant.core
    core = types.ModuleType("homeassistant.core")

    class HomeAssistant:
        def __init__(self) -> None:
            self.config_entries = _ConfigEntriesManager()

    class _ConfigEntriesManager:
        def __init__(self) -> None:
            self.forwarded: list[tuple[str, list[Any]]] = []
            self.unloaded: list[tuple[str, list[Any]]] = []
            self.reloaded: list[str] = []

        async def async_forward_entry_setups(
            self, entry: Any, platforms: list[Any]
        ) -> None:
            self.forwarded.append((entry.entry_id, list(platforms)))

        async def async_unload_platforms(
            self, entry: Any, platforms: list[Any]
        ) -> bool:
            self.unloaded.append((entry.entry_id, list(platforms)))
            return True

        async def async_reload(self, entry_id: str) -> None:
            self.reloaded.append(entry_id)

    core.HomeAssistant = HomeAssistant  # type: ignore[attr-defined]
    core.callback = lambda fn: fn  # type: ignore[attr-defined]
    sys.modules["homeassistant.core"] = core

    # homeassistant.config_entries
    ce = types.ModuleType("homeassistant.config_entries")

    class ConfigEntry(Generic[T]):
        def __init__(
            self,
            *,
            entry_id: str = "entry_1",
            title: str = "SAJ R6-10K-S3",
            data: dict[str, Any] | None = None,
            options: dict[str, Any] | None = None,
            unique_id: str | None = None,
        ) -> None:
            self.entry_id = entry_id
            self.title = title
            self.data = dict(data or {})
            self.options = dict(options or {})
            self.unique_id = unique_id
            self.runtime_data: Any = None
            self._unload_callbacks: list[Any] = []
            self._update_listeners: list[Any] = []

        def add_update_listener(self, listener: Any) -> Any:
            self._update_listeners.append(listener)
            return lambda: None

        def async_on_unload(self, func: Any) -> None:
            self._unload_callbacks.append(func)

    class AbortFlow(Exception):
        def __init__(self, reason: str) -> None:
            super().__init__(reason)
            self.reason = reason

    class ConfigFlow:
        def __init_subclass__(cls, domain: str | None = None, **kwargs: Any) -> None:
            super().__init_subclass__(**kwargs)
            cls.domain = domain

        def __init__(self) -> None:
            self.hass: Any = None
            self._unique_id: str | None = None
            self._entries: list[ConfigEntry[Any]] = []
            self._reconfigure_entry: ConfigEntry[Any] | None = None

        def _async_current_entries(self) -> list[ConfigEntry[Any]]:
            return list(self._entries)

        async def async_set_unique_id(self, unique_id: str) -> None:
            self._unique_id = unique_id

        def _abort_if_unique_id_configured(self) -> None:
            for entry in self._entries:
                if entry.unique_id == self._unique_id:
                    raise AbortFlow("already_configured")

        def _get_reconfigure_entry(self) -> ConfigEntry[Any]:
            assert self._reconfigure_entry is not None
            return self._reconfigure_entry

        def async_show_form(
            self,
            *,
            step_id: str,
            data_schema: Any = None,
            errors: dict[str, str] | None = None,
        ) -> dict[str, Any]:
            return {
                "type": "form",
                "step_id": step_id,
                "data_schema": data_schema,
                "errors": errors or {},
            }

        def async_create_entry(
            self, *, title: str, data: dict[str, Any]
        ) -> dict[str, Any]:
            return {
                "type": "create_entry",
                "title": title,
                "data": data,
            }

        def async_abort(self, *, reason: str) -> dict[str, Any]:
            return {"type": "abort", "reason": reason}

        def async_update_reload_and_abort(
            self,
            entry: ConfigEntry[Any],
            *,
            data_updates: dict[str, Any] | None = None,
        ) -> dict[str, Any]:
            if data_updates:
                entry.data.update(data_updates)
            return {
                "type": "abort",
                "reason": "reconfigure_successful",
                "updated_data": dict(entry.data),
            }

    class OptionsFlow:
        def async_show_form(
            self, *, step_id: str, data_schema: Any = None
        ) -> dict[str, Any]:
            return {"type": "form", "step_id": step_id, "data_schema": data_schema}

        def async_create_entry(
            self, *, title: str, data: dict[str, Any]
        ) -> dict[str, Any]:
            return {"type": "create_entry", "title": title, "data": data}

    ce.ConfigEntry = ConfigEntry  # type: ignore[attr-defined]
    ce.ConfigFlow = ConfigFlow  # type: ignore[attr-defined]
    ce.ConfigFlowResult = dict  # type: ignore[attr-defined]
    ce.OptionsFlow = OptionsFlow  # type: ignore[attr-defined]
    ce.AbortFlow = AbortFlow  # type: ignore[attr-defined]
    sys.modules["homeassistant.config_entries"] = ce

    # homeassistant.helpers.*
    helpers = types.ModuleType("homeassistant.helpers")
    sys.modules["homeassistant.helpers"] = helpers

    # device_registry
    dev_reg = types.ModuleType("homeassistant.helpers.device_registry")

    @dataclass
    class DeviceInfo:
        identifiers: set[tuple[str, str]] = field(default_factory=set)
        name: str | None = None
        manufacturer: str | None = None
        model: str | None = None
        sw_version: str | None = None

    dev_reg.DeviceInfo = DeviceInfo  # type: ignore[attr-defined]
    sys.modules["homeassistant.helpers.device_registry"] = dev_reg

    # entity_platform
    ent_plat = types.ModuleType("homeassistant.helpers.entity_platform")
    ent_plat.AddEntitiesCallback = Any  # type: ignore[attr-defined]
    sys.modules["homeassistant.helpers.entity_platform"] = ent_plat

    # update_coordinator
    uc = types.ModuleType("homeassistant.helpers.update_coordinator")

    class UpdateFailed(Exception):
        pass

    class DataUpdateCoordinator(Generic[T]):
        def __init__(
            self,
            hass: HomeAssistant,
            logger: Any,
            *,
            name: str,
            update_interval: timedelta | None = None,
            config_entry: Any = None,
        ) -> None:
            self.hass = hass
            self.logger = logger
            self.name = name
            self.update_interval = update_interval
            self.config_entry = config_entry
            self.data: T | None = None
            self.last_update_success: bool = False

        async def _async_update_data(self) -> T:
            raise NotImplementedError

        async def async_refresh(self) -> None:
            try:
                self.data = await self._async_update_data()
                self.last_update_success = True
            except UpdateFailed:
                self.last_update_success = False

        async def async_config_entry_first_refresh(self) -> None:
            try:
                self.data = await self._async_update_data()
                self.last_update_success = True
            except UpdateFailed as err:
                self.last_update_success = False
                raise ConfigEntryNotReady(str(err)) from err

    class CoordinatorEntity(Generic[T]):
        def __init__(self, coordinator: T) -> None:
            self.coordinator = coordinator

        @property
        def available(self) -> bool:
            return bool(getattr(self.coordinator, "last_update_success", False))

    uc.UpdateFailed = UpdateFailed  # type: ignore[attr-defined]
    uc.DataUpdateCoordinator = DataUpdateCoordinator  # type: ignore[attr-defined]
    uc.CoordinatorEntity = CoordinatorEntity  # type: ignore[attr-defined]
    sys.modules["homeassistant.helpers.update_coordinator"] = uc

    # homeassistant.components.*
    comps = types.ModuleType("homeassistant.components")
    sys.modules["homeassistant.components"] = comps

    # sensor
    sensor_mod = types.ModuleType("homeassistant.components.sensor")

    class SensorDeviceClass(StrEnum):
        POWER = "power"
        ENERGY = "energy"
        VOLTAGE = "voltage"
        CURRENT = "current"
        FREQUENCY = "frequency"
        TEMPERATURE = "temperature"
        TIMESTAMP = "timestamp"

    class SensorStateClass(StrEnum):
        MEASUREMENT = "measurement"
        TOTAL_INCREASING = "total_increasing"

    @dataclass(frozen=True, kw_only=True)
    class SensorEntityDescription:
        key: str
        translation_key: str | None = None
        device_class: SensorDeviceClass | None = None
        state_class: SensorStateClass | None = None
        native_unit_of_measurement: str | None = None
        suggested_display_precision: int | None = None
        entity_category: EntityCategory | None = None
        icon: str | None = None

    class SensorEntity:
        _attr_unique_id: str | None = None
        _attr_device_info: DeviceInfo | None = None
        _attr_has_entity_name: bool = False
        _attr_translation_key: str | None = None
        _attr_device_class: Any = None
        _attr_entity_category: Any = None

        @property
        def unique_id(self) -> str | None:
            return self._attr_unique_id

        @property
        def device_info(self) -> DeviceInfo | None:
            return self._attr_device_info

    sensor_mod.SensorDeviceClass = SensorDeviceClass  # type: ignore[attr-defined]
    sensor_mod.SensorStateClass = SensorStateClass  # type: ignore[attr-defined]
    sensor_mod.SensorEntityDescription = SensorEntityDescription  # type: ignore[attr-defined]
    sensor_mod.SensorEntity = SensorEntity  # type: ignore[attr-defined]
    sys.modules["homeassistant.components.sensor"] = sensor_mod

    # binary_sensor
    bs_mod = types.ModuleType("homeassistant.components.binary_sensor")

    class BinarySensorDeviceClass(StrEnum):
        CONNECTIVITY = "connectivity"

    class BinarySensorEntity:
        _attr_unique_id: str | None = None
        _attr_device_info: DeviceInfo | None = None
        _attr_has_entity_name: bool = False
        _attr_translation_key: str | None = None
        _attr_device_class: Any = None
        _attr_entity_category: Any = None

        @property
        def unique_id(self) -> str | None:
            return self._attr_unique_id

        @property
        def device_info(self) -> DeviceInfo | None:
            return self._attr_device_info

    bs_mod.BinarySensorDeviceClass = BinarySensorDeviceClass  # type: ignore[attr-defined]
    bs_mod.BinarySensorEntity = BinarySensorEntity  # type: ignore[attr-defined]
    sys.modules["homeassistant.components.binary_sensor"] = bs_mod

    # diagnostics
    diag_mod = types.ModuleType("homeassistant.components.diagnostics")

    def async_redact_data(data: dict[str, Any], to_redact: set[str]) -> dict[str, Any]:
        return {
            k: ("**REDACTED**" if k in to_redact else v)
            for k, v in data.items()
        }

    diag_mod.async_redact_data = async_redact_data  # type: ignore[attr-defined]
    sys.modules["homeassistant.components.diagnostics"] = diag_mod

    # network
    net_mod = types.ModuleType("homeassistant.components.network")

    async def async_get_adapters(hass: Any) -> list[dict[str, Any]]:
        return []

    net_mod.async_get_adapters = async_get_adapters  # type: ignore[attr-defined]
    comps.network = net_mod  # type: ignore[attr-defined]
    sys.modules["homeassistant.components.network"] = net_mod
