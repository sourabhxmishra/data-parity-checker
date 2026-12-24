"""Generate synthetic demo tables with known, injected differences.

Fictional company: Sunrise Valley Senior Living. All names are fake (Faker).
Left = old pipeline output, right = new pipeline output with:
- 3 rows missing, 2 new rows, 5 changed statuses, date-format change on all rows.
"""
import csv
import random
from pathlib import Path

from faker import Faker

fake = Faker("en_IN")
Faker.seed(42)
random.seed(42)
OUT = Path(__file__).parent.parent / "data" / "sample"
OUT.mkdir(parents=True, exist_ok=True)

rows = []
for i in range(1, 101):
    rows.append({
        "appointment_id": str(i),
        "resident_name": fake.name(),
        "community": random.choice(["Sunrise Valley North", "Sunrise Valley South", "Sunrise Valley East"]),
        "status": random.choice(["scheduled", "completed", "cancelled"]),
        "visit_date": f"2026-01-{random.randint(1, 28):02d}",
        "care_hours": str(random.choice([1, 2, 3, 4])),
    })

right = []
for r in rows:
    if r["appointment_id"] in ("7", "23", "58"):  # missing in new pipeline
        continue
    r2 = dict(r)
    r2["visit_date"] = r["visit_date"] + "T00:00:00"  # format-only change
    if r["appointment_id"] in ("3", "11", "19", "42", "77"):  # real changes
        r2["status"] = "completed" if r["status"] != "completed" else "cancelled"
    right.append(r2)
for i in (101, 102):  # new rows only in new pipeline
    right.append({
        "appointment_id": str(i), "resident_name": fake.name(),
        "community": "Sunrise Valley North", "status": "scheduled",
        "visit_date": "2026-01-29T00:00:00", "care_hours": "2",
    })

for name, data in (("appointments_old.csv", rows), ("appointments_new.csv", right)):
    with (OUT / name).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(data)
print(f"Wrote {len(rows)} old / {len(right)} new rows to {OUT}")
