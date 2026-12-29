# Security Policy

## Architectural Security Guarantees

**SAJ R6 Local** is engineered from the ground up as a **strictly read-only** local integration:

1. **Read-Only Protocol Enforcement:**
   - Only **Modbus Function Code `0x03` (Read Holding Registers)** is implemented and permitted.
   - No write function codes (`0x05`, `0x06`, `0x0F`, `0x10`, etc.) exist anywhere in the codebase.
   - No arbitrary register reads, user-supplied addresses, Home Assistant write services, or inverter control commands exist.
   - Only three fixed, auditable register blocks (`0x4000` x 75, `0x4071` x 9, `0x40BF` x 8) can ever be requested.
2. **Strict Network Boundary:**
   - Only RFC 1918 private IPv4 addresses (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`) **or** IPv4 addresses belonging to an active local subnet of the Home Assistant host (`homeassistant.components.network`) are accepted.
   - Public IPs outside the Home Assistant's local subnet, loopback (`127.0.0.0/8`), link-local (`169.254.0.0/16`), multicast, IPv6, URLs, embedded ports, and DNS hostnames are rejected.
   - Fixed TCP port `502` and Unit ID `1`.
   - No active network/port scanning is performed.
3. **Zero Cloud & Zero Telemetry:**
   - Operates 100% over local LAN without internet access.
   - Requires no SAJ cloud credentials, passwords, or API tokens.
   - Exposes no HTTP endpoints or external servers.
   - Diagnostics (`diagnostics.py`) automatically redact IP addresses and device identifiers.

## Important Notice on Modbus TCP Network Security

Standard **Modbus TCP does not provide native authentication or encryption**. While this integration strictly enforces read-only operation, it **cannot prevent other devices on the same network** from sending Modbus write commands directly to your inverter on TCP port 502.

### Recommended Network Hardening

- Place your solar inverter on an isolated **IoT VLAN**.
- Configure your firewall to allow TCP port `502` traffic **exclusively** from your Home Assistant server's IP address to the inverter's IP address.
- Block all other LAN/guest clients and any inbound WAN access to port `502`.

## Reporting a Vulnerability

If you discover a security issue in this integration:

1. **Do not** open a public issue with sensitive details or real network information.
2. Use GitHub's **Private Vulnerability Reporting** (Security Advisories) once the repository is published, or contact the repository maintainer privately.
3. Include steps to reproduce and the affected version.
