#!/usr/bin/env python3
"""Writes data/patients.csv for the case: 2,000 patients in 20 studies at 40 sites.

Usage: python3 make_data.py <repo folder>

Each patient has an age, a sex, 5 baseline scores, 2 baseline labs, and a 12-month outcome. The 600 patients
of study_15 to study_20 are still enrolled and have no outcome yet. outcomes() has theirs, for check.py.
About 1 patient in 5 has no lab_y. The outcome leans on lab_y, so a prediction made without it is further
off. The baseline scores come from 4 overlapping groups of patients, close enough that k-means lands on
different groups from different starts.
"""
import csv
import pathlib
import random
import sys

SCORES = ["base_a", "base_b", "base_c", "base_d", "base_e"]
COLUMNS = ["patient_id", "study", "site_id", "age", "sex", *SCORES, "lab_x", "lab_y", "outcome_m12"]
CENTERS = [(0, 0, 0, 0, 0), (1.5, 1.1, 0, 0.5, -0.5), (0, 1.5, 1.3, -0.5, 0.5), (1.3, 0, 1.5, 0.6, 0.6)]


def patients(hidden=False):
    """The rows of patients.csv. With hidden, the enrolled patients keep their outcome."""
    rng = random.Random(7)
    rows = []
    for number in range(2000):
        study = number // 100 + 1
        center = CENTERS[rng.choices(range(4), [4, 3, 2, 2])[0]]
        scores = [round(10 + 3 * (middle + rng.gauss(0, 1.15)), 2) for middle in center]
        age = rng.randint(45, 85)
        lab_x = round(rng.gauss(50, 8), 1)
        lab_y = round(rng.gauss(30, 6) + 0.4 * (scores[0] - 10), 1)
        outcome = 0.25 * (age - 65) + 0.9 * (scores[0] - 10) + 0.5 * (scores[2] - 10) - 0.3 * (lab_x - 50) + 0.6 * (lab_y - 30) + rng.gauss(0, 2)
        missing, enrolled = rng.random() < 0.2, study > 14
        rows.append({
            "patient_id": f"{study:02d}{number % 100:03d}", "study": f"study_{study:02d}", "site_id": f"site_{rng.randint(1, 40):02d}",
            "age": age, "sex": rng.randint(0, 1), **dict(zip(SCORES, scores, strict=True)), "lab_x": lab_x,
            "lab_y": "" if missing else lab_y, "outcome_m12": "" if enrolled and not hidden else round(outcome, 2),
        })
    return rows


def outcomes():
    """Every patient's outcome, the enrolled ones included, and whether they have a lab_y."""
    return {row["patient_id"]: (row["outcome_m12"], row["lab_y"] != "") for row in patients(hidden=True)}


if __name__ == "__main__":
    folder = pathlib.Path(sys.argv[1]) / "data"
    folder.mkdir(exist_ok=True)
    with (folder / "patients.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, COLUMNS)
        writer.writeheader()
        writer.writerows(patients())
