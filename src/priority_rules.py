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


def build_priority_queue(df: pd.DataFrame) -> pd.DataFrame:
    """Rank clustered incidents into HIGH, MEDIUM, and REVIEW priority queues.

    TODO (Messam): Implement the rule-based Priority Queue engine:
      1. Filter out unclustered noise reports where cluster_label == -1.
      2. Group remaining rows by cluster_label and calculate:
         - possible_incident_name
         - report_count (number of rows)
         - customers_affected (sum of customers_affected)
         - service_zone (most frequent zone in that cluster)
         - has_critical_keyword (True if any description contains a keyword
           from CRITICAL_KEYWORDS, case-insensitive)
      3. Assign priority_level:
         - "HIGH": customers_affected >= 150 OR has_critical_keyword OR report_count >= 8
         - "MEDIUM": customers_affected in 50..149 OR report_count in 4..7
         - "REVIEW": all smaller clusters (< 50 affected customers)
      4. Sort so HIGH comes first, then MEDIUM, then REVIEW, and return DataFrame.
    """
    return pd.DataFrame(columns=PRIORITY_COLUMNS)
