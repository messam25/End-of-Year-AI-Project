# AI Outage Intelligence — Project C

**Smart Caribbean Utilities · Associate of Science in AI End-of-Year Project (2026)**

A Streamlit research prototype that clusters synthetic utility customer outage reports by spatial proximity using **DBSCAN**, compares clustering performance against a **fixed-distance grid baseline**, visualizes incident clusters on an interactive **Folium** map, and ranks incidents into a rule-based **Priority Queue** for control-room operators.

---

## Project Folder Structure & Ownership

| File Path | Owner | Purpose in the System |
| --- | --- | --- |
| `requirements.txt` | Messam | Pinned Python dependencies for one-command setup. |
| `.gitignore` | Messam | Standard Python, venv, and `.env` exclusions. |
| `README.md` | Messam & Sonya | Project overview, setup instructions, and documented limitations. |
| `app.py` | Messam & Yasin | Main Streamlit dashboard routing all `src/` modules into the UI. |
| `data/synthetic_outage_reports.csv` | Javoy | Raw synthetic dataset (84 fictional outage reports + hidden `incident_id` labels). |
| `data/final_clustered_backup.csv` | Sonya | Saved backup output containing cleaned reports and cluster results. |
| `docs/data_notes.md` | Team / Javoy | Documented synthetic data assumptions, coordinates, and privacy rules. |
| `docs/evaluation_results.md` | Team / Tia | Full DBSCAN vs. baseline evaluation results, metrics explained, and limitations. |
| `docs/research_log.md` | Team | Research questions, options considered, decisions, and sources. |
| `docs/contribution_log.md` | Team | Team member ownership of files and roles. |
| `docs/Feature_Guide.pdf` | Team | Plain-language guide explaining how every feature of the app works. |
| `src/__init__.py` | Messam | Marks `src/` as an importable Python package. |
| `src/generate_synthetic_data.py` | Javoy | Optional synthetic dataset generator script. |
| `src/data_pipeline.py` | Sherwin | CSV loader/validator and fixed-distance grid baseline grouper. |
| `src/clustering.py` | Jovaughn (Vidal) | DBSCAN clustering model grouping nearby GPS reports into possible incidents. |
| `src/map_view.py` | Jovaughn (Vidal) | Folium interactive outage map with color-coded clusters and boundaries. |
| `src/priority_rules.py` | Messam | Transparent rule-based Priority Queue ranking incidents (HIGH, MEDIUM, REVIEW). |
| `src/evaluation.py` | Tia | Scoring script comparing DBSCAN vs. Baseline against hidden `incident_id` labels. |
| `src/ui_metrics.py` | Yasin | Streamlit top KPI cards, Service Zone bar chart, and evaluation scorecard. |
| `tests/test_scenarios.py` | Sonya | Automated scenario checks and backup CSV generator. |

---

## Local Setup & Run Commands

1. **Create and activate a virtual environment** (recommended: Python 3.10–3.12 for prebuilt wheels matching the pinned versions in `requirements.txt`):
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   # macOS/Linux:
   source .venv/bin/activate
   ```
2. **Install required libraries**:
   ```bash
   pip install -r requirements.txt
   ```
3. **Run the automated test & backup generator**:
   ```bash
   python tests/test_scenarios.py
   ```
4. **Launch the interactive Streamlit dashboard**:
   ```bash
   streamlit run app.py
   ```

---

## Evaluation Results

Measured by `python tests/test_scenarios.py` against hidden ground-truth `incident_id` labels (`incident_id` is never passed to DBSCAN):

### Normal Storm Load (84 Synthetic Reports)
| Method | Cluster Agreement (%) | Adjusted Rand Index (ARI) | V-Measure |
| --- | --- | --- | --- |
| **DBSCAN (Haversine, `eps_km=0.8`, `min_samples=3`)** | **100.0%** | **1.000** | **1.000** |
| **Fixed-Distance Grid Baseline (`0.015°`)** | **85.7%** | **0.859** | **0.929** |
| **DBSCAN Improvement** | **+14.3%** | **+0.141** | **+0.071** |

### Noisy / Overlapping Storm Stress Test (98 Reports, 30-Min Time Window)
- **DBSCAN (Haversine + Time Window):** **98.0%** (`96/98` correct, `2` drifted GPS edge reports missed as noise, `0` merged/split) vs. **Fixed-Distance Baseline:** **83.7%** (**+14.3%** improvement).
- **Time-Window Separation:** Spatial-only clustering produces **8** clusters (merging a delayed repeat outage 90 min later into Incident #1); enabling the **30-minute time window** separates it cleanly into **9** clusters across all 3 priority tiers (`HIGH`, `MEDIUM`, `REVIEW`).

### Additional Automated Checks
- **Scenario 2 (Over-Tight Radius, `eps_km=0.1`):** `18/84` reports fall into unclustered noise (`-1`).
- **Scenario 3 (Backup Fallback CSV):** Verified 84-row clustered output saved to `data/final_clustered_backup.csv`.
- **Scenario 5 (Offline Backup Fallback):** Verified automatic fallback to `data/final_clustered_backup.csv` when primary CSV is unavailable.

---

## Key Dashboard Features
- **Haversine Great-Circle DBSCAN + Optional Time Window:** Accurate kilometer-based clustering with an interactive sidebar time-window filter (`10–120 min`).
- **Live Report Simulator:** One-click *"Simulate New Storm Cluster (+4 Reports)"* button and custom single-report form to demonstrate new incidents forming live on stage.
- **Explainable Color-Coded Priority Queue:** Ranks incidents into `HIGH`, `MEDIUM`, and `REVIEW` with a transparent `Priority Reason` column and an expandable `Isolated Reports for Review` section.
- **Interactive Jamaica Map:** Strictly bounded to Jamaica with smooth fractional zoom, click-to-zoom into incident dots, a `Jump to Incident on Map` selector, `Reset View` button, and a built-in Map Legend.
- **Offline Backup Mode:** Sidebar toggle + automatic fallback to `data/final_clustered_backup.csv` for reliable live demos.

---

## Known Limitations & Operational Scope

- **Spatial grouping, not root-cause diagnosis:** DBSCAN groups reports solely by spatial proximity (and optional time window); it does **not** diagnose the root physical cause of an electrical outage.
- **GPS coordinate dependency:** Clustering accuracy depends on accurate customer GPS coordinates; poor or missing location data can merge nearby separate faults or leave reports unclustered (`-1`).
- **Decision-support only:** The priority queue is a decision-support tool—the human control-room operator always remains in control.
- **Simulated data disclaimer:** All service zones, reports, and incident labels are fictional and simulated for research prototype demonstration only; results demonstrate software behavior rather than performance on live utility grid data.
