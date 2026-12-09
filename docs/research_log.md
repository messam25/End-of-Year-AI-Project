# Research Log

*AI Outage Intelligence (Project C) - Smart Caribbean Utilities, AI End-of-Year Project (2026)*

This log records the questions we investigated, the options we considered, what we decided and why.
Dates show when each decision was put into the project. Numbers in square brackets, such as [1],
refer to the Reference List in Section 11.

---

## 1. Problem Definition

| | |
| --- | --- |
| **Date** | 2026-11-17 |
| **Question** | How can a utility control room turn a flood of individual storm outage reports into a small set of actionable incidents? |
| **Findings** | During storms, many customers report the same fault. Operators need reports grouped by location (and time) and ranked by urgency. |
| **Decision** | Build a decision-support prototype that clusters reports spatially, ranks them with transparent rules, and shows them on a map. The human operator stays in control. |
| **Sources** | Project Research & Build Guide |

---

## 2. Choosing a Clustering Algorithm

| | |
| --- | --- |
| **Date** | 2026-11-24 |
| **Question** | Which unsupervised method best groups outage reports by location? |
| **Options considered** | **K-Means [2]:** needs the number of clusters (`k`) in advance and assigns every point, including noise, to a cluster. **Fixed grid:** simple, but hard cell borders split or merge real incidents. **DBSCAN [1]:** density-based, finds the number of clusters itself, marks isolated points as noise (`-1`), handles irregular shapes. |
| **Decision** | **DBSCAN** using scikit-learn [4, 5]. The number of storm incidents is unknown ahead of time, and isolated reports should not be forced into a group. |
| **Sources** | [1], [2], [3], [4], [5] |

---

## 3. Distance Measure for GPS Coordinates

| | |
| --- | --- |
| **Date** | 2026-11-26 |
| **Question** | How should distance between latitude/longitude points be measured? |
| **Findings** | Euclidean distance on raw degrees is inaccurate because the Earth is curved and a degree of longitude shrinks away from the equator. The Haversine formula gives great-circle distance [6]. |
| **Decision** | Use **Haversine distance** with mean Earth radius 6371.0088 km [7], so the radius setting (`eps_km`) is in real kilometres. scikit-learn's `metric="haversine"` (radians) is used for spatial-only runs [4]; a precomputed Haversine matrix is used when the time window is on. |
| **Sources** | [4], [6], [7] |

---

## 4. Tuning DBSCAN Parameters

| | |
| --- | --- |
| **Date** | 2026-11-26 |
| **Question** | What values of `eps` (radius) and `min_samples` should be used? |
| **Experiments** | Default `eps_km = 0.8`, `min_samples = 3` grouped all 6 incidents perfectly on the normal dataset. A deliberately tight `eps_km = 0.1` left 18 of 84 reports as noise (Scenario 2), confirming that too small a radius breaks incidents apart. |
| **Decision** | Default `eps_km = 0.8`, `min_samples = 3`, with sidebar sliders (0.2-3.0 km, 2-6 reports) so the operator can adjust. |
| **Future work** | Justify `eps` more formally with a k-distance (elbow) plot and a parameter sweep, as recommended in [3]. |
| **Sources** | [1], [3] |

---

## 5. Separating Repeat Outages with Time

| | |
| --- | --- |
| **Date** | 2026-11-26 |
| **Question** | How do we stop two outages at the same place but different times from being merged? |
| **Findings** | Spatial-only DBSCAN merged a repeat outage 90 minutes after Incident #1 into the same cluster (8 clusters instead of 9). Spatio-temporal variants of DBSCAN treat points as neighbours only if they are close in both space and time [8]. |
| **Decision** | Add an optional **time window** (default 30 min, range 10-120). Pairs of reports further apart in time are treated as too far apart to be neighbours. This produced 9 correct clusters. |
| **Sources** | [8] |

---

## 6. Synthetic Data Design

| | |
| --- | --- |
| **Date** | 2026-11-24 to 2026-11-25 |
| **Question** | How do we test the system without real (private) customer data? |
| **Decision** | Generate 84 fictional reports in Kingston / St. Andrew: 6 incidents (8-18 reports each, within ±0.0015°, 15-20 min windows) plus 6 isolated noise reports. Store the true answer in a hidden `incident_id` column used only for evaluation. A stress-test variant adds GPS jitter, extra incidents, a delayed repeat outage and 2 drifted GPS points. See `docs/data_notes.md`. |
| **Privacy** | No real names, addresses, account or meter numbers. |
| **Sources** | Project Research & Build Guide (Section 15.1) |

---

## 7. Evaluation Method

| | |
| --- | --- |
| **Date** | 2026-11-26 |
| **Question** | How do we prove DBSCAN is better than a simple method? |
| **Decision** | Compare against a **fixed-distance grid baseline** (0.015° cells). Score both with majority-vote **Cluster Agreement %**, plus the **Adjusted Rand Index** [9] and **V-Measure** [10] from scikit-learn [11], and an error breakdown (missed as noise, split/merged, noise false alarms). See `docs/evaluation_results.md`. |
| **Sources** | [9], [10], [11] |

---

## 8. Prioritisation Approach

| | |
| --- | --- |
| **Date** | 2026-11-26 |
| **Question** | Should incident priority be learned by a model or set by rules? |
| **Decision** | **Transparent rules**, because there is no labelled priority data and operators need to see why an incident was flagged. HIGH: critical keyword (hospital, clinic, water pump, school, line is down), 150+ customers, or 8+ reports. MEDIUM: 50-149 customers or 4-7 reports. Otherwise REVIEW. Each incident shows a written Priority Reason. |
| **Future work** | Thresholds and keywords should be validated with real utility operators. |
| **Sources** | Team design decision |

---

## 9. Tools and Libraries

| Tool | Version | Why we chose it |
| --- | --- | --- |
| Python | 3.10-3.12 recommended | Team familiarity, strong data science ecosystem |
| Streamlit [12] | 1.39.0 | Fast interactive dashboard without front-end code |
| pandas / NumPy | 2.2.3 / 2.1.2 | Data loading, cleaning and maths |
| scikit-learn [5] | 1.5.2 | DBSCAN and clustering evaluation metrics |
| Folium + streamlit-folium [13] | 0.18.0 / 0.23.1 | Interactive Leaflet maps inside Streamlit |

---

## 10. Problems Encountered and Fixes

| Date | Problem | Fix |
| --- | --- | --- |
| 2026-11-25 | Map could be scrolled away from Jamaica | Locked map bounds to Jamaica and added smooth zoom |
| 2026-11-26 | Repeat outage merged with Incident #1 | Added optional time window filter |
| 2026-11-26 | Live demo could fail if main CSV was missing | Added automatic backup CSV fallback and Offline Backup Mode |

---

## 11. Reference List

1. Ester, M., Kriegel, H.-P., Sander, J., & Xu, X. (1996). A density-based algorithm for discovering clusters in large spatial databases with noise. *Proceedings of the 2nd International Conference on Knowledge Discovery and Data Mining (KDD-96)*, 226-231.
2. MacQueen, J. (1967). Some methods for classification and analysis of multivariate observations. *Proceedings of the Fifth Berkeley Symposium on Mathematical Statistics and Probability*, 1, 281-297.
3. Schubert, E., Sander, J., Ester, M., Kriegel, H.-P., & Xu, X. (2017). DBSCAN revisited, revisited: Why and how you should (still) use DBSCAN. *ACM Transactions on Database Systems, 42*(3), Article 19.
4. scikit-learn developers. *sklearn.cluster.DBSCAN*. https://scikit-learn.org/stable/modules/generated/sklearn.cluster.DBSCAN.html
5. Pedregosa, F., et al. (2011). Scikit-learn: Machine learning in Python. *Journal of Machine Learning Research, 12*, 2825-2830.
6. Sinnott, R. W. (1984). Virtues of the Haversine. *Sky and Telescope, 68*(2), 159.
7. Moritz, H. (2000). Geodetic Reference System 1980. *Journal of Geodesy, 74*(1), 128-133.
8. Birant, D., & Kut, A. (2007). ST-DBSCAN: An algorithm for clustering spatial-temporal data. *Data & Knowledge Engineering, 60*(1), 208-221.
9. Hubert, L., & Arabie, P. (1985). Comparing partitions. *Journal of Classification, 2*(1), 193-218.
10. Rosenberg, A., & Hirschberg, J. (2007). V-Measure: A conditional entropy-based external cluster evaluation measure. *Proceedings of EMNLP-CoNLL 2007*, 410-420.
11. scikit-learn developers. *Clustering performance evaluation*. https://scikit-learn.org/stable/modules/clustering.html#clustering-performance-evaluation
12. Streamlit. *Streamlit documentation*. https://docs.streamlit.io
13. Folium contributors. *Folium documentation*. https://python-visualization.github.io/folium/
