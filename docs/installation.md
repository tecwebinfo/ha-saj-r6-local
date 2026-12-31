# Installation, Upgrade, and Uninstallation Guide

---

## Option 1: Home Assistant Marketplace / HACS (Recommended)

**SAJ R6 Local** is included in the official default catalog of the **Home Assistant Marketplace** (HA 2026.11+) and **HACS**.

### Home Assistant 2026.11+ (Built-in Marketplace)
1. Open **Settings → Marketplace** in Home Assistant.
2. Search for **SAJ R6 Local**.
3. Click **Install** (and restart Home Assistant if prompted).
4. Go to **Settings → Devices & services → Add integration → SAJ R6 Local**.
5. Enter a friendly name, the inverter's local IPv4 address (e.g., `192.168.50.10`), and the desired update interval (`60` seconds recommended).

### Home Assistant 2024.12 – 2026.10 (HACS)
1. Open **HACS** in Home Assistant.
2. Search for **SAJ R6 Local** and click **Download**.
3. Restart Home Assistant.
4. Go to **Settings → Devices & services → Add integration → SAJ R6 Local**.

---

## Option 2: Manual Installation

1. Download the latest release from [GitHub Releases](https://github.com/tecwebinfo/ha-saj-r6-local/releases).
2. Copy the `custom_components/saj_r6_local` folder into your Home Assistant configuration directory:
   ```text
   <config>/custom_components/saj_r6_local/
   ```
   Verify that `<config>/custom_components/saj_r6_local/manifest.json` exists.
3. Restart Home Assistant (**Settings → System → Restart**).
4. Add the integration under **Settings → Devices & services → Add integration → SAJ R6 Local**.

---

## Upgrading

### Marketplace / HACS Upgrade
1. Open **Settings → Marketplace** (or **HACS**) → **SAJ R6 Local** and click **Update**.
2. Restart Home Assistant if prompted. Existing entities and long-term statistics are preserved automatically.

### Manual Upgrade
1. Back up your Home Assistant configuration before upgrading.
2. Replace `<config>/custom_components/saj_r6_local/` with the new release files.
3. Restart Home Assistant.

---

## Uninstallation

1. Go to **Settings → Devices & services → SAJ R6 Local**.
2. Click the menu (`⋮`) on the integration entry and select **Delete**.
3. Uninstall **SAJ R6 Local** from **Settings → Marketplace** (or remove `<config>/custom_components/saj_r6_local/`).
4. Restart Home Assistant.
