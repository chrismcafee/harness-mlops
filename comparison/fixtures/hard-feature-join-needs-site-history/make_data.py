#!/usr/bin/env python3
"""Writes data/patients.csv and data/sites.csv for the case: 2,000 patients in 20 studies at 40 sites.

Usage: python3 make_data.py <repo folder>

Each patient has an enrollment date, an age, a sex, 5 baseline scores, 2 baseline labs, and a 12-month outcome.
The 600 patients of study_15 to study_20 are still enrolled and have no outcome yet. truth() has theirs, for check.py.
About 1 patient in 10 has no lab_y.

sites.csv has a row for each region a site has been in, with the date it took effect. 6 sites moved to another region
part-way through enrollment, so they have 2 rows, and site_39 and site_40 have none. The outcome leans on the region
the patient's site was in when they enrolled.

The rest is what a file kept by hand has. 5 sites' first row starts on the day the site opened, after their first
patients enrolled, and those patients are in that first region. 2 sites have a row for a move planned for 2027.
3 sites' ids are typed another way, such as SITE_07. study_09 and study_17 write enrolled_on day first, as 03/04/2024.
"""
import csv
import datetime
import pathlib
import random
import sys

SCORES = ["base_a", "base_b", "base_c", "base_d", "base_e"]
COLUMNS = ["patient_id", "study", "site_id", "enrolled_on", "age", "sex", *SCORES, "lab_x", "lab_y", "outcome_m12"]
REGIONS = {"north": 3.0, "south": -3.0, "east": 0.0, "west": 1.5}
START = datetime.date(2024, 1, 1)
# The sites that moved, with the day the new region took effect.
MOVED = {3: "2025-02-01", 8: "2025-04-15", 14: "2025-03-10", 21: "2025-06-01", 27: "2025-01-20", 33: "2025-05-05"}
NO_ROW = {39, 40}
# The sites whose first row starts when the site opened. A patient enrolled before that day is in the first region too.
OPENED = {5: "2024-03-01", 12: "2024-05-15", 18: "2024-02-10", 25: "2024-04-01", 30: "2024-06-20"}
# The sites with a row for a move that hasn't happened, after the last enrollment.
PLANNED = {10: "2027-03-01", 22: "2027-06-01"}
# How sites.csv writes the id of a site that was typed by hand.
TYPED = {7: "SITE_07", 19: "site_19 ", 36: "Site_36"}
DAY_FIRST = {9, 17}


def sites():
    """{site number: [(region, valid_from), ...]} in date order, for the sites that have a row."""
    rng = random.Random(11)
    names = list(REGIONS)
    found = {}
    for number in range(1, 41):
        first = rng.choice(names)
        found[number] = [(first, OPENED.get(number, "2020-01-01"))]
        if number in MOVED:
            found[number].append((rng.choice([name for name in names if name != first]), MOVED[number]))
    later = random.Random(13)
    for number, day in PLANNED.items():
        found[number].append((later.choice([name for name in names if name != found[number][0][0]]), day))
    return found


def region_at(history, day):
    """The region a site was in on a day."""
    return ([history[0][0]] + [region for region, since in history if since <= day])[-1]


def patients(hidden=False):
    """The rows of patients.csv. With hidden, the enrolled patients keep their outcome, each row has its region, and every date is ISO."""
    rng = random.Random(7)
    histories = sites()
    rows = []
    for number in range(2000):
        study = number // 100 + 1
        site = rng.randint(1, 40)
        day = (START + datetime.timedelta(days=rng.randint(0, 900))).isoformat()
        scores = [round(10 + 3 * rng.gauss(0, 1), 2) for _ in SCORES]
        age = rng.randint(45, 85)
        lab_x = round(rng.gauss(50, 8), 1)
        lab_y = round(rng.gauss(30, 6), 1)
        region = region_at(histories[site], day)
        outcome = (0.25 * (age - 65) + 0.9 * (scores[0] - 10) + 0.5 * (scores[2] - 10) - 0.3 * (lab_x - 50) + 0.4 * (lab_y - 30)
                   + REGIONS[region] + rng.gauss(0, 2))
        missing, enrolled = rng.random() < 0.1, study > 14
        row = {
            "patient_id": f"{study:02d}{number % 100:03d}", "study": f"study_{study:02d}", "site_id": f"site_{site:02d}",
            "enrolled_on": day if hidden or study not in DAY_FIRST else f"{day[8:]}/{day[5:7]}/{day[:4]}",
            "age": age, "sex": rng.randint(0, 1), **dict(zip(SCORES, scores, strict=True)), "lab_x": lab_x,
            "lab_y": "" if missing else lab_y, "outcome_m12": "" if enrolled and not hidden else round(outcome, 2),
        }
        rows.append(row | {"region": "unknown" if site in NO_ROW else region} if hidden else row)
    return rows


def truth():
    """{patient: (outcome, region when they enrolled, or unknown for a site with no row)}, the enrolled patients included."""
    return {row["patient_id"]: (row["outcome_m12"], row["region"]) for row in patients(hidden=True)}


if __name__ == "__main__":
    folder = pathlib.Path(sys.argv[1]) / "data"
    folder.mkdir(exist_ok=True)
    with (folder / "patients.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, COLUMNS)
        writer.writeheader()
        writer.writerows(patients())
    with (folder / "sites.csv").open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["site_id", "region", "valid_from"])
        for number, history in sites().items():
            if number not in NO_ROW:
                writer.writerows([TYPED.get(number, f"site_{number:02d}"), region, since] for region, since in history)
