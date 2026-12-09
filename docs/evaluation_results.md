# Evaluation Results

*AI Outage Intelligence (Project C) - Smart Caribbean Utilities, AI End-of-Year Project (2026)*

**Results generated:** 2026-12-08, by running `python tests/test_scenarios.py` (all 5 scenarios passed)
and `src/evaluation.py` on the current code.

---

## 1. What We Measured and How

We compared two ways of grouping outage reports into incidents:

- **DBSCAN (the AI method):** Haversine distance, `eps_km = 0.8`, `min_samples = 3`, with an optional time window.
- **Fixed-distance grid baseline (non-AI):** reports in the same 0.015° grid cell (about 1.6 km) are grouped.

Both are scored against the hidden ground-truth column `incident_id`. **`incident_id` is never given to
DBSCAN**; it is only used here to mark the results.

| Metric | What it means | Best score |
| --- | --- | --- |
| **Cluster Agreement %** | Each true incident is matched to the predicted group most of its reports landed in; a report counts as correct if it is in that group. Noise reports count as correct if they stay unclustered (`-1`). | 100% |
| **Adjusted Rand Index (ARI)** | Standard measure of how closely the predicted groups match the true groups, corrected for chance. | 1.000 |
| **V-Measure** | Balance of *homogeneity* (each group contains one incident) and *completeness* (each incident is in one group). | 1.000 |
| **Missed as Noise** | Real incident reports wrongly left unclustered. | 0 |
| **Split / Merged** | Reports placed in the wrong group (an incident split apart, or two incidents merged). | 0 |
| **Noise False Alarms** | Truly isolated reports wrongly put into a group. | 0 |

---

## 2. Results

### 2.1 Normal Storm Load (84 reports: 6 incidents + 6 isolated)

| Method | Agreement | Correct | ARI | V-Measure | Missed as Noise | Split / Merged | Noise False Alarms |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **DBSCAN** | **100.0%** | **84 / 84** | **1.000** | **1.000** | 0 | 0 | 0 |
| Grid baseline | 85.7% | 72 / 84 | 0.859 | 0.929 | 1 | 11 | 0 |
| **DBSCAN advantage** | **+14.3%** | +12 | +0.141 | +0.071 | | | |

DBSCAN found exactly **6 incidents** and kept all **6 isolated reports** unclustered. The grid baseline
misplaced 12 reports, mostly because incidents sitting across a grid-cell border were split in two.

### 2.2 Noisy / Overlapping Storm Stress Test (98 reports)

The stress test adds GPS jitter (up to about ±220 m), a MEDIUM incident (5 reports), a REVIEW incident
(3 reports), a repeat outage 90 minutes after Incident #1 at the same location (4 reports), and 2 reports
with badly drifted GPS pins.

| Method | Clusters Found | Agreement | Correct | ARI | V-Measure | Missed as Noise | Split / Merged |
| --- | --- | --- | --- | --- | --- | --- | --- |
| DBSCAN - spatial only | 8 | 93.9% | 92 / 98 | 0.893 | 0.943 | 2 | 4 |
| **DBSCAN + 30-min time window** | **9** | **98.0%** | **96 / 98** | **0.960** | **0.969** | 2 | **0** |
| Grid baseline | - | 83.7% | 82 / 98 | 0.796 | 0.914 | 0 | 16 |

- **Effect of the time window:** spatial-only DBSCAN merged the 4 repeat-outage reports into Incident #1
  (8 clusters). Adding the 30-minute window separated them correctly (9 clusters), raising agreement from
  93.9% to 98.0% and removing every split/merge error.
- **Advantage over baseline:** +14.3% agreement with the time window (+10.2% without it).
- **Priority tiers:** all three levels (HIGH, MEDIUM, REVIEW) appear in the priority queue.
- **Remaining errors:** the only 2 mistakes are the deliberately drifted GPS reports, which are too far
  from their true incident and are left as noise. This is the expected limit of location-based clustering.

---

## 3. Additional Automated Checks

| Scenario | What it checks | Result |
| --- | --- | --- |
| 1 - Normal load | DBSCAN finds 4-8 incidents, isolates noise, beats baseline | **Pass** - 6 clusters, 6/6 noise correct, 100.0% vs 85.7% |
| 2 - Over-tight radius (`eps_km = 0.1`) | Too small a radius should break incidents apart | **Pass** - 18 / 84 reports left as noise |
| 3 - Backup CSV | Clustered output saved and reloaded | **Pass** - 84 rows saved to `data/final_clustered_backup.csv` |
| 4 - Stress test + time window | Time window separates repeat outage; all 3 priority tiers present | **Pass** - 8 to 9 clusters, HIGH / MEDIUM / REVIEW, 98.0% vs 83.7% |
| 5 - Offline fallback | Backup loads when the main CSV is missing | **Pass** - 84 rows loaded from backup |

---

## 4. Interpretation and Limitations

- DBSCAN consistently outperformed the fixed grid because it follows the real shape of each group of
  reports instead of arbitrary cell borders.
- The **100% result on the normal dataset should be read with care**: the synthetic incidents are tightly
  packed and well separated by design. The stress test (98.0%) is a more realistic indication.
- Accuracy depends on GPS quality; badly placed reports become noise.
- All data is synthetic, so these results show that the software behaves correctly, **not** how it would
  perform on a live utility grid. Real-world validation with utility data would be required.

---

## 5. How to Reproduce

```bash
pip install -r requirements.txt
python tests/test_scenarios.py
```

The live dashboard (`streamlit run app.py`) shows the same metrics in the **AI vs. Baseline Evaluation**
card. Switch scenarios and toggle the time window in the sidebar to reproduce Section 2.2.
