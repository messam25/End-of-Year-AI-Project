"""Synthetic Outage Dataset Generator (Owner: Javoy).

Generates the 84 fictional outage reports (6 true incidents + 6 isolated NOISE
reports) in ``data/synthetic_outage_reports.csv``.
"""

from pathlib import Path

from data_generation import generate_synthetic_outages


def generate_synthetic_dataset(
    output_path: str = "data/synthetic_outage_reports.csv",
    seed: int = 42,
) -> Path:
    """Generate the 84-row synthetic outage reports CSV and return its Path."""
    generate_synthetic_outages(output_path=output_path, seed=seed)
    return Path(output_path)


if __name__ == "__main__":
    out_file = generate_synthetic_dataset()
    print(f"Generated 84 synthetic outage reports at: {out_file}")
