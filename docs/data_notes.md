# Data Notes & Synthetic Simulation Assumptions

*(Research & Build Guide Section 15.1 — Owner: Javoy & Team)*

## 1. Overview & Privacy Rules
- **Status:** Simulated Utility Data (Research Prototype Only).
- **Privacy Compliance:** No real customer names, street addresses, account numbers, or meter IDs are used. All descriptions, zones, and report counts are fictional.

## 2. Geographic Scope (Fictional Kingston / St. Andrew Grid)
- **Latitude range:** `17.9800` to `18.0600`
- **Longitude range:** `-76.8400` to `-76.7400`
- **Fictional Service Zones:**
  - `Synthetic Zone A`
  - `Synthetic Zone B`
  - `Synthetic Zone C`

## 3. Target Dataset Blueprint (84 Total Reports)
| Ground-Truth ID | Service Zone | Report Count | Center Coordinates (Lat, Lon) | Time Window (2026-11-17) | Notes |
| --- | --- | --- | --- | --- | --- |
| `INC_01` | `Synthetic Zone A` | 18 | `18.0125, -76.7920` (±0.0015°) | `09:10:00` – `09:25:00` | Includes critical facility keywords (e.g., `"critical hospital"`), `customers_affected` 15–45 |
| `INC_02` | `Synthetic Zone A` | 14 | `18.0280, -76.7810` (±0.0015°) | `09:15:00` – `09:35:00` | Includes `"line is down"` descriptions |
| `INC_03` | `Synthetic Zone B` | 16 | `18.0050, -76.7650` (±0.0015°) | `09:20:00` – `09:40:00` | — |
| `INC_04` | `Synthetic Zone B` | 12 | `17.9920, -76.7880` (±0.0015°) | `09:30:00` – `09:50:00` | — |
| `INC_05` | `Synthetic Zone C` | 10 | `18.0410, -76.8120` (±0.0015°) | `09:40:00` – `10:00:00` | — |
| `INC_06` | `Synthetic Zone C` | 8 | `18.0350, -76.7550` (±0.0015°) | `09:45:00` – `10:05:00` | — |
| `NOISE` | Zones A, B, C | 6 | At least `0.0200°` from any cluster center | Spread across window | Isolated standalone reports expected to remain `-1` |

## 4. Schema
Exact 8 required CSV columns (lowercase, underscores, no spaces):
`report_id,timestamp,latitude,longitude,service_zone,description,customers_affected,incident_id`

> **CRITICAL RULE:** `incident_id` is hidden ground truth used **only** by `src/evaluation.py` to measure cluster agreement. It must **never** be passed to DBSCAN (`src/clustering.py`).
