"""Synthetic Outage Dataset Generator (Owner: Javoy).

Optional helper script to generate the 84 fictional outage reports
(6 true incidents + 6 isolated NOISE reports) in
``data/synthetic_outage_reports.csv``.
"""

from pathlib import Path

REQUIRED_COLUMNS = [
    "report_id",
    "timestamp",
    "latitude",
    "longitude",
    "service_zone",
    "description",
    "customers_affected",
    "incident_id",
]


def generate_synthetic_dataset(
    output_path: str = "data/synthetic_outage_reports.csv",
) -> Path:
    """Generate the 84-row synthetic outage reports CSV.

    TODO (Javoy): Implement synthetic report generation matching docs/data_notes.md:
      - Coordinates centered around Kingston / St. Andrew
        (lat 17.9800..18.0600, lon -76.8400..-76.7400).
      - Service zones: "Synthetic Zone A", "Synthetic Zone B", "Synthetic Zone C".
      - 6 True Incidents (varying +-0.0015 deg around cluster centers):
          * INC_01 (Synthetic Zone A, 18 reports): 18.0125, -76.7920 (09:10-09:25)
          * INC_02 (Synthetic Zone A, 14 reports): 18.0280, -76.7810 (09:15-09:35)
          * INC_03 (Synthetic Zone B, 16 reports): 18.0050, -76.7650 (09:20-09:40)
          * INC_04 (Synthetic Zone B, 12 reports): 17.9920, -76.7880 (09:30-09:50)
          * INC_05 (Synthetic Zone C, 10 reports): 18.0410, -76.8120 (09:40-10:00)
          * INC_06 (Synthetic Zone C, 8 reports):  18.0350, -76.7550 (09:45-10:05)
      - 6 Isolated Noise Reports (incident_id="NOISE") across Zones A, B, C,
        placed at least 0.0200 degrees away from any cluster center.
      - Write to output_path with index=False and no trailing blank lines.
    """
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    # Skeleton placeholder: leaves existing CSV header intact until implemented.
    if not target.exists():
        target.write_text(",".join(REQUIRED_COLUMNS) + "\n", encoding="utf-8")
    return target


if __name__ == "__main__":
    out_file = generate_synthetic_dataset()
    print(f"Dataset target ready at: {out_file}")
