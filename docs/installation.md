# Installation, Upgrade, and Uninstallation Guide

> **Note:** `SAJ R6 Local` is not yet part of the official default HACS catalog. You can install it manually or as a HACS custom repository once published on GitHub.

---

## Option 1: Manual Installation (Recommended for Beta Testing)

1. Download or locate the release archive (`saj-r6-local-0.1.0-beta.1.zip`) or clone the repository.
2. Extract the archive and copy the `custom_components/saj_r6_local` folder into your Home Assistant configuration directory:
   ```text
   <config>/custom_components/saj_r6_local/
   ```
   Verify that `<config>/custom_components/saj_r6_local/manifest.json` exists.
3. Restart Home Assistant (**Settings → System → Restart**).
4. Add the integration via UI:
   - Go to **Settings → Devices & services → Add integration**.
   - Search for **SAJ R6 Local**.
   - Enter a friendly name, the inverter's private IPv4 address (e.g., `192.168.50.10`), and the desired update interval (`60` seconds recommended).

---

## Option 2: Home Assistant Marketplace / HACS Custom Repository

### Home Assistant 2026.11+ (Built-in Marketplace)
1. Open **Settings → Marketplace** in Home Assistant.
2. Click the menu (`⋮`) in the top-right corner and select **Custom repositories**.
3. Enter `https://github.com/tecwebinfo/ha-saj-r6-local` and select category **Integration**.
4. Click **Add**, locate **SAJ R6 Local**, and click **Download**.
5. Restart Home Assistant.
6. Add the integration under **Settings → Devices & services → Add integration → SAJ R6 Local**.

### Home Assistant 2024.12 – 2026.10 (HACS)
1. Open **HACS** in Home Assistant.
2. Click the menu (`⋮`) in the top-right corner and select **Custom repositories**.
3. Enter `https://github.com/tecwebinfo/ha-saj-r6-local` and select category **Integration**.
4. Click **Add**, locate **SAJ R6 Local**, and click **Download**.
5. Restart Home Assistant.
6. Add the integration under **Settings → Devices & services → Add integration → SAJ R6 Local**.

---

## Upgrading

### Manual Upgrade
1. Stop or back up your Home Assistant configuration before upgrading.
2. Replace the contents of `<config>/custom_components/saj_r6_local/` with the new release files.
3. Restart Home Assistant. Existing entities and long-term statistics are preserved automatically.

### HACS Upgrade
1. Open **HACS → SAJ R6 Local** and click **Update**.
2. Restart Home Assistant.

---

## Uninstallation

1. Go to **Settings → Devices & services → SAJ R6 Local**.
2. Click the menu (`⋮`) on the integration entry and select **Delete**.
3. Remove `<config>/custom_components/saj_r6_local/` (or remove via HACS).
4. Restart Home Assistant.
