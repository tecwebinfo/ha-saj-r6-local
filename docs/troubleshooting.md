# Troubleshooting Guide

## 1. "Could not connect to the inverter on TCP port 502"

- **Check time of day:** Many grid-tied solar inverters power down or enter deep sleep at night when there is no PV voltage. Try adding the integration during daylight hours.
- **Verify IP address:** Confirm the inverter's current IPv4 address in your router's DHCP table. Assign a **DHCP reservation (static lease)** so the IP does not change.
- **Check firewall / VLAN rules:** Ensure your Home Assistant host is permitted to reach TCP port `502` on the inverter's IP.
- **Single-client limitation:** Some SAJ Wi-Fi modules handle only one Modbus TCP connection at a time. Make sure no other polling script, Node-RED flow, or Home Assistant Modbus YAML entry is querying port `502` simultaneously.

## 2. "Invalid IP address"

For security, **SAJ R6 Local** accepts only bare IPv4 addresses that belong to RFC 1918 private ranges (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`) **or** to an active local subnet configured on your Home Assistant server.

Do not include `http://`, `:502`, spaces, or DNS hostnames (like `inverter.local`).

## 3. Sensors Become `Unavailable` at Night

This is **expected behavior** for grid-tied inverters that shut down without solar irradiation:
- Telemetry sensors report `unavailable` instead of fake `0` values.
- The **Communication status** binary sensor cleanly reports `Disconnected` (`off`).
- The **Last successful update** sensor keeps the timestamp of the last valid reading.
- Only one informational message is logged when the inverter goes offline; polling resumes automatically at sunrise.

## 4. "Unexpected Modbus frame" (`invalid_response`)

- Confirm your inverter is a **SAJ R6** model using the `0x4000` register map.
- Older SAJ R5 / Sununo Plus inverters use `0x0100` or `0x8F00` maps and are not compatible with this integration.

## 5. Collecting Safe Diagnostics

To open a bug report safely:
1. Go to **Settings → Devices & services → SAJ R6 Local**.
2. Click the menu (`⋮`) → **Download diagnostics**.
3. The exported JSON automatically redacts your IP address and device identifier. Review it before attaching to any public GitHub issue.
