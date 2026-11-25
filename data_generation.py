import csv
import os
import random
from datetime import datetime, timedelta


def generate_synthetic_outages(
    output_path: str = "data/synthetic_outage_reports.csv",
    seed: int = 42,
) -> None:
    """Generate 84 synthetic outage reports across 6 incidents + isolated noise."""
    random.seed(seed)

    incidents = [
        {
            "incident_id": "INC_01",
            "zone": "Synthetic Zone A",
            "count": 18,
            "lat": 18.0125,
            "lon": -76.7920,
            "start": datetime(2026, 11, 17, 9, 10, 0),
            "duration_min": 15,
            "descriptions": [
                "Power is out on my street",
                "Transformer spark near critical hospital",
                "No electricity here",
                "Sudden blackout across the block",
                "Loud pop from pole and power went out",
                "Hospital backup generator kicked in after outage",
                "Complete loss of power on main avenue",
                "Lights flickered twice then went completely dead",
            ],
            "cust_range": (15, 45),
        },
        {
            "incident_id": "INC_02",
            "zone": "Synthetic Zone A",
            "count": 14,
            "lat": 18.0280,
            "lon": -76.7810,
            "start": datetime(2026, 11, 17, 9, 15, 0),
            "duration_min": 20,
            "descriptions": [
                "The line is down across road",
                "Lights went off nearby",
                "Tree branch snapped overhead wire",
                "Downed power line blocking traffic",
                "No power in our apartment building",
                "Streetlights and homes dark in this area",
            ],
            "cust_range": (10, 35),
        },
        {
            "incident_id": "INC_03",
            "zone": "Synthetic Zone B",
            "count": 16,
            "lat": 18.0050,
            "lon": -76.7650,
            "start": datetime(2026, 11, 17, 9, 20, 0),
            "duration_min": 20,
            "descriptions": [
                "Entire plaza lost electricity",
                "No power at the intersection shops",
                "Feeder trip reported by neighbors",
                "Power outage affecting whole commercial strip",
                "AC and lights went out suddenly",
                "Zero electricity on the avenue",
            ],
            "cust_range": (12, 40),
        },
        {
            "incident_id": "INC_04",
            "zone": "Synthetic Zone B",
            "count": 12,
            "lat": 17.9920,
            "lon": -76.7880,
            "start": datetime(2026, 11, 17, 9, 30, 0),
            "duration_min": 20,
            "descriptions": [
                "Substation hum stopped and power died",
                "Residential lane completely out of power",
                "Outage started a few minutes ago",
                "No electricity in our housing scheme",
                "Power cut off across multiple homes",
            ],
            "cust_range": (8, 30),
        },
        {
            "incident_id": "INC_05",
            "zone": "Synthetic Zone C",
            "count": 10,
            "lat": 18.0410,
            "lon": -76.8120,
            "start": datetime(2026, 11, 17, 9, 40, 0),
            "duration_min": 20,
            "descriptions": [
                "Hillside road has no power",
                "Transformer fuse blew on the corner",
                "Power went out during morning work",
                "No electricity in upper residential area",
                "Whole cul-de-sac lost power",
            ],
            "cust_range": (10, 28),
        },
        {
            "incident_id": "INC_06",
            "zone": "Synthetic Zone C",
            "count": 8,
            "lat": 18.0520,
            "lon": -76.7980,
            "start": datetime(2026, 11, 17, 9, 45, 0),
            "duration_min": 20,
            "descriptions": [
                "Power out near the community clinic",
                "Overhead cable sparking and power lost",
                "No electricity on the north ridge",
                "Sudden outage affecting local businesses",
            ],
            "cust_range": (10, 32),
        },
    ]

    noise_points = [
        {"lat": 17.9825, "lon": -76.8340, "zone": "Synthetic Zone B", "ts": datetime(2026, 11, 17, 9, 12, 15), "desc": "Single house breaker or meter issue", "cust": 1},
        {"lat": 18.0575, "lon": -76.7450, "zone": "Synthetic Zone C", "ts": datetime(2026, 11, 17, 9, 27, 40), "desc": "Flickering lights at isolated property", "cust": 2},
        {"lat": 17.9850, "lon": -76.7480, "zone": "Synthetic Zone B", "ts": datetime(2026, 11, 17, 9, 53, 10), "desc": "Brief voltage drop on corner shop", "cust": 3},
        {"lat": 18.0490, "lon": -76.8360, "zone": "Synthetic Zone C", "ts": datetime(2026, 11, 17, 10, 4, 20), "desc": "Unexplained individual meter outage", "cust": 1},
        {"lat": 18.0195, "lon": -76.8290, "zone": "Synthetic Zone A", "ts": datetime(2026, 11, 17, 9, 48, 5), "desc": "Partial phase loss at single residence", "cust": 2},
        {"lat": 18.0340, "lon": -76.7510, "zone": "Synthetic Zone A", "ts": datetime(2026, 11, 17, 10, 9, 50), "desc": "Isolated service drop disconnect", "cust": 1},
    ]

    rows = []
    for inc in incidents:
        for i in range(inc["count"]):
            lat = round(inc["lat"] + random.uniform(-0.0015, 0.0015), 6)
            lon = round(inc["lon"] + random.uniform(-0.0015, 0.0015), 6)
            ts = inc["start"] + timedelta(seconds=random.randint(0, inc["duration_min"] * 60))
            desc = inc["descriptions"][i] if i < len(inc["descriptions"]) else random.choice(inc["descriptions"])
            cust = random.randint(*inc["cust_range"])
            rows.append({
                "timestamp": ts,
                "latitude": f"{lat:.6f}",
                "longitude": f"{lon:.6f}",
                "service_zone": inc["zone"],
                "description": desc,
                "customers_affected": cust,
                "incident_id": inc["incident_id"],
            })

    for np_item in noise_points:
        rows.append({
            "timestamp": np_item["ts"],
            "latitude": f"{np_item['lat']:.6f}",
            "longitude": f"{np_item['lon']:.6f}",
            "service_zone": np_item["zone"],
            "description": np_item["desc"],
            "customers_affected": np_item["cust"],
            "incident_id": "NOISE",
        })

    rows.sort(key=lambda r: r["timestamp"])

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    headers = [
        "report_id",
        "timestamp",
        "latitude",
        "longitude",
        "service_zone",
        "description",
        "customers_affected",
        "incident_id",
    ]

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        for idx, r in enumerate(rows, start=1):
            writer.writerow({
                "report_id": f"REP_{idx:03d}",
                "timestamp": r["timestamp"].strftime("%Y-%m-%d %H:%M:%S"),
                "latitude": r["latitude"],
                "longitude": r["longitude"],
                "service_zone": r["service_zone"],
                "description": r["description"],
                "customers_affected": r["customers_affected"],
                "incident_id": r["incident_id"],
            })


if __name__ == "__main__":
    generate_synthetic_outages()