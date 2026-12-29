# Configuration & Energy Dashboard Guide

## Initial Setup (UI)

1. Navigate to **Settings → Devices & services → Add integration → SAJ R6 Local**.
2. Fill in:
   - **Inverter name:** Friendly name for the device (default: `SAJ R6-10K-S3`).
   - **Local IPv4 address:** Private RFC 1918 IPv4 address of the inverter (e.g., `192.168.50.10`). Public IPs, DNS hostnames, URLs, and ports are rejected for security.
   - **Update interval:** Choose between `30`, `60` (default), `120`, or `300` seconds.
3. The integration tests read-only Modbus TCP communication on port `502` (Unit ID `1`) before saving.

> **Tip:** Perform the initial setup during daylight hours when the inverter is powered on and responding on port `502`.

---

## Changing the Polling Interval (Options)

1. Go to **Settings → Devices & services → SAJ R6 Local**.
2. Click **Configure** (gear icon).
3. Select the new polling interval (`30`, `60`, `120`, or `300` seconds) and submit.

---

## Updating the Inverter IP Address (Reconfigure)

Because entities use a permanent internal UUID rather than the IP address, you can safely update the inverter IP if it changes on your network:

1. Go to **Settings → Devices & services → SAJ R6 Local**.
2. Click the menu (`⋮`) on your device entry and select **Reconfigure**.
3. Enter the new private IPv4 address and submit. All entities and long-term statistics remain intact.

---

## Home Assistant Energy Dashboard

1. Open **Settings → Dashboards → Energy**.
2. Under **Solar production**, click **Add solar production**.
3. Select the **Lifetime energy generated** sensor (e.g., `sensor.saj_r6_10k_s3_lifetime_energy_generated`).

> **Important:**
> - Always prefer the **Lifetime energy generated** (`energy_lifetime`) sensor as the Energy Dashboard source.
> - **Do not** add `today`, `month`, `year`, and `lifetime` simultaneously, or Home Assistant will quadruple-count your solar production.
> - The integration never modifies your existing Energy Dashboard configuration automatically.

---

## Combining with a Shelly Pro 3EM (Optional)

**SAJ R6 Local** works completely independently of any grid meter. If you also have a bidirectional grid meter such as a **Shelly Pro 3EM** in Home Assistant:

- **Grid Consumption (Imported):** `sensor.shelly_pro3em_total_active_energy`
- **Return to Grid (Exported):** `sensor.shelly_pro3em_total_active_returned_energy`
- **Solar Production:** `sensor.saj_r6_10k_s3_lifetime_energy_generated`

For any matching time period (without battery storage), Home Assistant automatically calculates household consumption using:

```text
Home Consumption = Solar Production + Grid Import − Grid Export
```

You can also create an optional Template Sensor in `configuration.yaml` for real-time household power (`W`):

```yaml
template:
  - sensor:
      - name: "Estimated Home Power Consumption"
        unique_id: estimated_home_power_consumption
        unit_of_measurement: "W"
        device_class: power
        state_class: measurement
        state: >
          {% set solar = states('sensor.saj_r6_10k_s3_ac_generation_power') | float(0) %}
          {% set grid = states('sensor.shelly_pro3em_total_active_power') | float(0) %}
          {{ [solar + grid, 0] | max | round(0) }}
```

*(Adjust the sign of `grid` depending on whether your Shelly Pro 3EM reports grid import as positive and export as negative.)*
