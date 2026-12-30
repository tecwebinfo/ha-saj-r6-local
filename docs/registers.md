# Modbus TCP Protocol & Register Map (SAJ R6-10K-S3)

## Transport Parameters

| Parameter | Value |
| --- | --- |
| Protocol | Modbus TCP |
| TCP Port | `502` (fixed) |
| Unit ID / Slave ID | `1` (fixed) |
| Permitted Function Code | `0x03` — Read Holding Registers (exclusively) |
| Byte Order | Big Endian |
| Word Order (32-bit) | High Word first (`(high << 16) \| low`) |
| Connection Strategy | One TCP connection per block, sequential, 300 ms delay between blocks |
| Total Timeout | 12 seconds |

---

## Approved Read-Only Modbus Blocks

The integration exclusively transmits these three audited frames:

| Block | Start Hex | Start Dec | Registers | Exact Modbus TCP Request Frame (Hex) |
| --- | --- | --- | --- | --- |
| Block 1 — Status & Grid | `0x4000` | 16384 | 75 | `00010000000601034000004b` |
| Block 2 — PV MPPTs | `0x4071` | 16497 | 9 | `000200000006010340710009` |
| Block 3 — Energy Counters | `0x40BF` | 16575 | 8 | `000300000006010340bf0008` |

---

## Validated Registers (Exposed as Sensors)

### Grid, AC Output & Thermal (Block 1, Base `0x4000`)

| Address | Offset | Name | Type | Scale | Unit | HA Sensor Key |
| --- | --- | --- | --- | --- | --- | --- |
| `0x4010` | `0x10` | Inverter Temperature | Int16 | `÷ 10` | °C | `inverter_temperature` |
| `0x4031` | `0x31` | Grid Voltage | UInt16 | `÷ 10` | V | `grid_voltage` |
| `0x4032` | `0x32` | Grid Current | UInt16 | `÷ 100` | A | `grid_current` |
| `0x4033` | `0x33` | Grid Frequency | UInt16 | `÷ 100` | Hz | `frequency` |
| `0x4049` | `0x49` | Inverter AC Active Power | UInt16 | `× 1` | W | `ac_power` |

### Photovoltaic MPPT Inputs (Block 2, Base `0x4071`)

| Address | Offset | Name | Type | Scale | Unit | HA Sensor Key |
| --- | --- | --- | --- | --- | --- | --- |
| `0x4071` | `0` | PV1 Voltage | UInt16 | `÷ 10` | V | `pv1_voltage` |
| `0x4072` | `1` | PV1 Current | UInt16 | `÷ 100` | A | `pv1_current` |
| `0x4073` | `2` | PV1 Power | UInt16 | `× 1` | W | `pv1_power` |
| `0x4074` | `3` | PV2 Voltage | UInt16 | `÷ 10` | V | `pv2_voltage` |
| `0x4075` | `4` | PV2 Current | UInt16 | `÷ 100` | A | `pv2_current` |
| `0x4076` | `5` | PV2 Power | UInt16 | `× 1` | W | `pv2_power` |
| `0x4077` | `6` | PV3 Voltage | UInt16 | `÷ 10` | V | `pv3_voltage` |
| `0x4078` | `7` | PV3 Current | UInt16 | `÷ 100` | A | `pv3_current` |
| `0x4079` | `8` | PV3 Power | UInt16 | `× 1` | W | `pv3_power` |

*Total PV DC Power (`dc_power`) is computed as `pv1_power + pv2_power + pv3_power`.*

### Energy Accumulators (Block 3, Base `0x40BF`)

| Addresses | Offsets | Name | Type | Scale | Unit | HA Sensor Key |
| --- | --- | --- | --- | --- | --- | --- |
| `0x40BF`–`0x40C0` | `0`–`1` | Energy Today | UInt32 (HW/LW) | `÷ 100` | kWh | `energy_today` |
| `0x40C1`–`0x40C2` | `2`–`3` | Energy This Month | UInt32 (HW/LW) | `÷ 100` | kWh | `energy_month` |
| `0x40C3`–`0x40C4` | `4`–`5` | Energy This Year | UInt32 (HW/LW) | `÷ 100` | kWh | `energy_year` |
| `0x40C5`–`0x40C6` | `6`–`7` | Lifetime Energy | UInt32 (HW/LW) | `÷ 100` | kWh | `energy_lifetime` |

> **Validation Note:** Energy accumulators showed consistent increments in live hardware readings and should be cross-checked periodically against the official SAJ app on your specific firmware revision.

---

## Registers Under Investigation (Not Exposed as Sensors Yet)

The following registers are present inside Block 1 (`0x4000`–`0x404A`) and are intentionally **not exposed as entities** until their semantics, signs, and scale factors are officially confirmed:

| Address | Suspected Purpose | Pending Validation |
| --- | --- | --- |
| `0x4000`–`0x4003` | Inverter RTC (Date/Time) | Byte packing confirmation across timezones |
| `0x4004` | Operational State | Full state-code enumeration |
| `0x4005`–`0x400E` | Fault / Alarm Bitfields | Official fault bit mapping |
| `0x400F`, `0x401A`, `0x401B` | Static Internal Constants | Confirmed invariant across load levels (not temperature sensors) |
| `0x4011` | Environment Temperature | Returns `0` on R6-10K-S3 (no separate ambient sensor populated) |
| `0x4035` | Grid Active Power (W) | Sign convention (import vs. export / Int16 vs. UInt16) |
| `0x4036` | Apparent Power (VA) | Scale and validation under reactive load |
| `0x4037` | Power Factor | Divisor (`1000`?) and signedness |
| `0x4046`–`0x4048` | Inverter Output Voltage / Current / Frequency | Exact distinction from grid-side `0x4031`–`0x4033` |

---

## Sentinel Values & Sanity Bounds

- `0xFFFF` (UInt16) and `0xFFFFFFFF` (UInt32) are treated as unavailable (`None`).
- Out-of-range values (e.g., AC power > `15,000 W`, frequency outside `40–70 Hz` when non-zero) are discarded to prevent long-term statistics corruption.
- Legacy SAJ register maps (`0x0100`, `0x6000`, `0x8F00`) do **not** respond on the R6-10K-S3.
