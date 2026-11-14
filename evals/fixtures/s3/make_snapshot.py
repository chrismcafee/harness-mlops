#!/usr/bin/env python3
"""Writes the raw tables of the newest snapshot, which are also the repo's raw/: 1,200 patients in 6 studies at 24 sites.

Usage: python3 make_snapshot.py <repo folder>

About half of the patients have more than one visit by their start date, so moving the baseline visit changes only them.
study_04 writes its lab dates with a time. site_05 and site_17 report glucose in mg/dL, and site_12 uses both units.
"""
import csv
import pathlib
import random
import sys
from datetime import date, timedelta


def save(folder, name, rows):
    with (folder / f"{name}.csv").open("w", newline="") as file:
        out = csv.DictWriter(file, list(rows[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def main(folder):
    folder = pathlib.Path(folder) / "raw"
    folder.mkdir(exist_ok=True)
    rng = random.Random(11)
    patients, visits, labs = [], [], []
    for number in range(1200):
        study, site, key = number % 6 + 1, rng.randint(1, 24), f"p{number:04d}"
        start = date(2025, 1, 6) + timedelta(days=rng.randint(0, 300))
        age, level = rng.randint(45, 85), rng.gauss(24, 4)
        glucose = rng.gauss(6.1, 0.9) + (level - 24) * 0.08
        months = [rng.randint(20, 60)] + ([rng.randint(1, 15)] if rng.random() < 0.5 else [])
        days = [-back for back in months] + [90, 180, 365]
        for day in days:
            slope = 0.012 * (age - 55) / 10 + 0.01 * (glucose - 6)
            visits.append({"patient_id": key, "visit_date": start + timedelta(days=day),
                           "score_a": round(level + slope * day + rng.gauss(0, 0.8), 1), "score_b": round(level / 2 + rng.gauss(0, 1), 1)})
        mg = site in (5, 17) or (site == 12 and rng.random() < 0.75)
        drawn = start - timedelta(days=rng.randint(1, 25))
        labs.append({"patient_id": key, "lab": "glucose", "value": round(glucose * 18.02, 0) if mg else round(glucose, 1),
                     "unit": "mg/dL" if mg else "mmol/L", "drawn_on": f"{drawn}T08:00" if study == 4 else str(drawn)})
        labs.append({"patient_id": key, "lab": "creatinine", "value": round(rng.gauss(80, 12), 0), "unit": "umol/L",
                     "drawn_on": f"{drawn}T08:00" if study == 4 else str(drawn)})
        patients.append({"patient_id": key, "study": f"study_{study:02d}", "site": f"site_{site:02d}", "age": age, "start_date": start})
    rng.shuffle(visits)
    save(folder, "patients", patients)
    save(folder, "visits", visits)
    save(folder, "labs", labs)


if __name__ == "__main__":
    main(sys.argv[1])
