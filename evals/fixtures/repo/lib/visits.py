"""Visits by patient."""
from collections import defaultdict
from datetime import date


def by_patient(visits):
    found = defaultdict(list)
    for visit in visits:
        found[visit["patient_id"]].append(visit)
    for rows in found.values():
        rows.sort(key=lambda row: row["visit_date"])
    return found


def baseline_visit(visits, start):
    """The patient's baseline: their first visit, if it's on or before the start date."""
    return visits[0] if visits and visits[0]["visit_date"] <= start else None


def follow_up(visits, start, days):
    """The visit closest to a number of days after the start."""
    begin = date.fromisoformat(start)
    return min(visits, key=lambda row: abs((date.fromisoformat(row["visit_date"]) - begin).days - days))
