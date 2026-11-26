"""Rule-Based Priority Queue Engine (Owner: Messam)."""

import pandas as pd

PRIORITY_COLUMNS = [
    "cluster_label",
    "possible_incident_name",
    "service_zone",
    "report_count",
    "customers_affected",
    "has_critical_keyword",
    "priority_level",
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


def _has_critical_keyword(descriptions: pd.Series) -> bool:
    """Return True if any description contains a critical facility/hazard keyword."""
    combined_text = " ".join(descriptions.fillna("").astype(str).str.lower())
    return any(keyword in combined_text for keyword in CRITICAL_KEYWORDS)


def _assign_priority_level(
    customers_affected: int,
    report_count: int,
    has_critical_keyword: bool,
) -> str:
    """Apply transparent, rule-based response priority classification."""
    if customers_affected >= 150 or has_critical_keyword or report_count >= 8:
        return "HIGH"
    if 50 <= customers_affected <= 149 or 4 <= report_count <= 7:
        return "MEDIUM"
    return "REVIEW"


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
        critical_flag = _has_critical_keyword(group["description"])
        priority = _assign_priority_level(
            customers_affected=total_customers,
            report_count=report_count,
            has_critical_keyword=critical_flag,
        )

        records.append(
            {
                "cluster_label": cluster_int,
                "possible_incident_name": incident_name,
                "service_zone": primary_zone,
                "report_count": report_count,
                "customers_affected": total_customers,
                "has_critical_keyword": critical_flag,
                "priority_level": priority,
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
