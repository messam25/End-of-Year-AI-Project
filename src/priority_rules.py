"""Rule-Based Priority Queue Engine with Explainable Reasons (Owner: Messam)."""

import pandas as pd

PRIORITY_COLUMNS = [
    "cluster_label",
    "possible_incident_name",
    "service_zone",
    "report_count",
    "customers_affected",
    "has_critical_keyword",
    "priority_level",
    "priority_reason",
]

CRITICAL_KEYWORDS = [
    "hospital",
    "clinic",
    "water pump",
    "school",
    "line is down",
]

PRIORITY_ORDER = {
    "HIGH": 0,
    "MEDIUM": 1,
    "REVIEW": 2,
}


def _find_critical_keywords(descriptions: pd.Series) -> list[str]:
    """Return all critical facility/hazard keywords found across cluster descriptions."""
    combined_text = " ".join(descriptions.fillna("").astype(str).str.lower())
    return [keyword for keyword in CRITICAL_KEYWORDS if keyword in combined_text]


def _classify_priority(
    customers_affected: int,
    report_count: int,
    matched_keywords: list[str],
) -> tuple[str, str]:
    """Return (priority_level, human_readable_reason) using transparent written rules."""
    high_reasons = []
    if matched_keywords:
        high_reasons.append(f"Critical keyword ({', '.join(matched_keywords)})")
    if customers_affected >= 150:
        high_reasons.append(f"{customers_affected} customers (>=150)")
    if report_count >= 8:
        high_reasons.append(f"{report_count} reports (>=8)")

    if high_reasons:
        return "HIGH", "; ".join(high_reasons)

    medium_reasons = []
    if 50 <= customers_affected <= 149:
        medium_reasons.append(f"{customers_affected} customers (50–149)")
    if 4 <= report_count <= 7:
        medium_reasons.append(f"{report_count} reports (4–7)")

    if medium_reasons:
        return "MEDIUM", "; ".join(medium_reasons)

    return "REVIEW", f"Smaller cluster ({customers_affected} customers, {report_count} reports)"


def build_priority_queue(df: pd.DataFrame) -> pd.DataFrame:
    """Rank clustered incidents into HIGH, MEDIUM, and REVIEW priority queues."""
    if df.empty or "cluster_label" not in df.columns:
        return pd.DataFrame(columns=PRIORITY_COLUMNS)

    # Filter out unclustered noise reports (cluster_label == -1).
    clustered_df = df[df["cluster_label"] != -1].copy()
    if clustered_df.empty:
        return pd.DataFrame(columns=PRIORITY_COLUMNS)

    records = []
    for cluster_id, group in clustered_df.groupby("cluster_label", sort=True):
        cluster_int = int(cluster_id)
        report_count = int(len(group))
        total_customers = int(
            pd.to_numeric(group["customers_affected"], errors="coerce")
            .fillna(0)
            .sum()
        )
        zone_mode = group["service_zone"].dropna().astype(str).mode()
        primary_zone = zone_mode.iloc[0] if not zone_mode.empty else "Unknown"

        incident_name = (
            str(group["possible_incident_name"].iloc[0])
            if "possible_incident_name" in group.columns
            else f"Possible Incident #{cluster_int + 1}"
        )
        matched_keywords = _find_critical_keywords(group["description"])
        priority, reason = _classify_priority(
            customers_affected=total_customers,
            report_count=report_count,
            matched_keywords=matched_keywords,
        )

        records.append(
            {
                "cluster_label": cluster_int,
                "possible_incident_name": incident_name,
                "service_zone": primary_zone,
                "report_count": report_count,
                "customers_affected": total_customers,
                "has_critical_keyword": bool(matched_keywords),
                "priority_level": priority,
                "priority_reason": reason,
            }
        )

    queue_df = pd.DataFrame(records, columns=PRIORITY_COLUMNS)
    queue_df["_priority_rank"] = queue_df["priority_level"].map(PRIORITY_ORDER).fillna(99)
    queue_df = (
        queue_df.sort_values(
            by=["_priority_rank", "customers_affected", "report_count"],
            ascending=[True, False, False],
        )
        .drop(columns=["_priority_rank"])
        .reset_index(drop=True)
    )
    return queue_df
