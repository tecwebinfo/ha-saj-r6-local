# Contributing to SAJ R6 Local

Contributions are welcome! Please follow these guidelines to keep the integration safe, reliable, and compliant with Home Assistant and HACS standards.

## Core Rules

1. **Strictly Read-Only:** Pull requests introducing Modbus write operations, inverter parameter modification, or control services will not be accepted.
2. **Evidence-Based Registers:** Never add sensors based on unverified or guessed registers. Document the register address, data type, byte/word order, scale factor, and real-world validation evidence.
3. **Privacy First:** Never commit real IP addresses, serial numbers, MAC addresses, Wi-Fi SSIDs, personal logs, or real household consumption data. Use synthetic fixtures only.
4. **No External Dependencies:** Keep the Modbus TCP reader in pure Python standard library (`asyncio`, `struct`, `ipaddress`).

## Running Tests Locally

```bash
python3 -m unittest discover -s tests -v
```

Or with `pytest` (in an isolated virtual environment):

```bash
pytest -v
```

## Pull Request Checklist

- [ ] All unit and security tests pass.
- [ ] Translations updated (`strings.json`, `en.json`, `pt.json`, `pt-BR.json`).
- [ ] Documentation updated (`docs/registers.md`, `CHANGELOG.md`).
- [ ] No private or personally identifiable data included.
