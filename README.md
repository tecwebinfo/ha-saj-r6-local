# SAJ R6 Local — Home Assistant Integration

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Version](https://img.shields.io/badge/version-1.1.1-brightgreen.svg)](CHANGELOG.md)
[![IoT Class: Local Polling](https://img.shields.io/badge/IoT%20Class-Local%20Polling-green.svg)](https://developers.home-assistant.io/docs/creating_integration_manifest/#iot-class)

**SAJ R6 Local** (`saj_r6_local`) is a **strictly read-only**, 100% local Home Assistant custom integration for monitoring **SAJ R6** photovoltaic inverters over your LAN via **Modbus TCP** (port `502`).

> **Português do Brasil:** Veja [README.pt-BR.md](README.pt-BR.md).

## Key Features

- **100% Local & Cloud-Free:** Communicates directly with the inverter over LAN; works with no internet connection and requires no SAJ cloud account, password, or API token.
- **Strictly Read-Only by Design:** Only Modbus **Function Code `0x03` (Read Holding Registers)** and three fixed, auditable register blocks are implemented. Zero write or control commands exist in the codebase.
- **Home Assistant Energy Dashboard Ready:** Exposes `TOTAL_INCREASING` energy sensors (`kWh`), recommending the lifetime energy counter as the solar production source.
- **Individual 3-MPPT Monitoring:** Tracks voltage, current, and power for PV1, PV2, and PV3 plus total DC power, conversion efficiency, rated power utilization, and MPPT imbalance.
- **Graceful Nighttime Handling:** When the inverter powers down at night, entities become `unavailable` (never reported as fake `0 W` from communication errors), logs stay quiet, and connectivity recovers automatically at sunrise.
- **Full UI Setup & Reconfiguration:** Configure via Home Assistant UI, change polling intervals (`30s`, `60s`, `120s`, `300s`), or update the inverter's IP address via **Reconfigure** without losing entities or long-term history.
- **Zero External Dependencies:** Pure Python standard library (`asyncio`, `struct`, `ipaddress`).

## Tested Equipment

| Manufacturer | Model | Rated Power | MPPTs | Grid | Communication | Status |
| --- | --- | --- | --- | --- | --- | --- |
| SAJ | **R6-10K-S3** | 10,000 W | 3 | Three-phase 127/220 V, 60 Hz | SAJ Wi-Fi Module (Modbus TCP :502) | **Validated** |

> Compatibility with other SAJ R6 models has **not** yet been confirmed on real hardware. Do not assume compatibility without testing.

## Entities Provided

- **Grid, AC Output & Thermal (6):** AC generation power (`W`), Total PV DC power (`W`), Grid voltage (`V`), Grid current (`A`), Grid frequency (`Hz`), Inverter temperature (`°C`).
- **Photovoltaic Strings (9):** PV1/PV2/PV3 Voltage (`V`), Current (`A`), Power (`W`).
- **Energy Accumulators (4):** Energy today, this month, this year, and lifetime (`kWh`, `TOTAL_INCREASING`).
- **Validated Derived & Diagnostics (4):** Conversion efficiency (`%`), Rated power utilization (`%`), MPPT power imbalance (`%`), Last successful update (`timestamp`).
- **Binary Sensor (1):** Communication status (`connectivity`).

## Installation

**SAJ R6 Local** is available in the official **Home Assistant Marketplace / HACS** default catalog:

1. Open **Settings → Marketplace** (or **HACS** on Home Assistant < 2026.11).
2. Search for **SAJ R6 Local** and click **Install**.
3. Restart Home Assistant if prompted, then go to **Settings → Devices & services → Add integration → SAJ R6 Local**.

See [docs/installation.md](docs/installation.md) for manual installation, upgrades, and uninstallation.

## Configuration & Energy Dashboard

See [docs/configuration.md](docs/configuration.md) for UI setup, Energy Dashboard configuration, and combining SAJ R6 Local with a **Shelly Pro 3EM** energy meter.

## Documentation

- [Installation Guide](docs/installation.md)
- [Configuration & Energy Dashboard](docs/configuration.md)
- [Modbus Protocol & Register Map](docs/registers.md)
- [Troubleshooting](docs/troubleshooting.md)
- [Lovelace Dashboards (YAML)](docs/dashboard.yaml)
- [Security Policy](SECURITY.md)
- [Contributing](CONTRIBUTING.md)

## Security Reminder

Standard Modbus TCP has no authentication or encryption. Although this integration is strictly read-only, we recommend isolating your inverter in an IoT VLAN and restricting TCP port `502` access to your Home Assistant server only. See [SECURITY.md](SECURITY.md).

## License

Licensed under the [MIT License](LICENSE).
