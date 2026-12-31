# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.1.1] - 2026-12-31

### Added
- **Smart daytime transient retry:** performs a single short retry (`2.0s`) when the inverter was already online and a read drops briefly (e.g., while the SAJ Wi-Fi module uploads to the cloud), preventing brief 60-second `unavailable` blips without adding extra retries while offline at night.

### Changed
- Updated `README.md`, `README.pt-BR.md`, and `docs/installation.md` to lead with direct search and installation from the official **Home Assistant Marketplace / HACS** default catalog.

## [1.1.0] - 2026-12-30

### Added
- **Inverter temperature sensor (`inverter_temperature`, `°C`):** reads register `0x4010` (`Int16 ÷ 10`, already inside Block 1 with zero extra Modbus traffic), validated on real SAJ R6-10K-S3 hardware against official SAJ app telemetry.
- Added signed 16-bit (`decode_int16`) register decoder with sentinel (`0x7FFF`/`0xFFFF`) and thermal sanity bounds (`-40.0 °C` to `125.0 °C`).
- Updated register documentation (`docs/registers.md`), Lovelace dashboard (`docs/dashboard.yaml`), translations (`en`, `pt`, `pt-BR`), and automated tests.

## [1.0.1] - 2026-12-30

### Fixed
- Removed duplicate brand asset copies (`logo.png`, `logo@2x.png`, `dark_icon.png`, `dark_icon@2x.png`, `dark_logo.png`, `dark_logo@2x.png`) per Hassfest `BRAND_IMAGES` validation, keeping `brand/icon.png` (256x256) and `brand/icon@2x.png` (512x512) for automatic Home Assistant fallback.

## [1.0.0] - 2026-12-29

### Added
- First stable release of **SAJ R6 Local** (`saj_r6_local`), validated on live SAJ R6-10K-S3 hardware and cross-checked against official SAJ cloud telemetry.
- Local Home Assistant IPv4 subnet validation alongside RFC 1918 private networks (`homeassistant.components.network`).
- Complete Home Assistant 2026.3+ local brand assets (`icon`, `logo`, `dark_icon`, `dark_logo` in 1x and 2x PNG).
- Full compatibility with Home Assistant Marketplace (2026.11+) and HACS.

## [0.1.0-beta.1] - 2026-12-29

### Added
- Initial read-only local Modbus TCP integration (`saj_r6_local`) for SAJ R6-10K-S3 inverters.
- Pure-stdlib asynchronous Modbus TCP reader strictly enforcing Function Code `0x03` (Read Holding Registers) across three fixed register blocks (`0x4000`, `0x4071`, `0x40BF`).
- Full UI ConfigFlow with private IPv4 validation, duplicate detection, live connection validation, ReconfigureFlow (IP update without losing entities), and OptionsFlow (30/60/120/300s polling intervals).
- 18 core telemetry sensors (AC/DC power, grid voltage/current/frequency, 3x MPPT voltage/current/power, daily/monthly/yearly/lifetime energy).
- 4 validated derived & diagnostic sensors (conversion efficiency, rated power utilization, MPPT power imbalance, last successful update timestamp).
- 1 connectivity binary sensor (`communication_status`) with clean nighttime offline handling (no log storms, never turns outages into zero generation).
- Redacted diagnostics support (`diagnostics.py`).
- Translations in English (`en`), Portuguese (`pt`), and Brazilian Portuguese (`pt-BR`).
- Complete documentation, Lovelace dashboards (standalone and Shelly Pro 3EM combined), automated test suite, and GitHub Actions workflows (Tests, Hassfest, HACS).
