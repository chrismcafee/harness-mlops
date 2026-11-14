"""Scores each patient's risk of leaving the study early."""
import importlib
from datetime import date

from lib import visits
from lib.tables import raw


def run(job, tables):
    module, name = job["anchor"].rsplit(".", 1)
    anchor = getattr(importlib.import_module(module), name)
    seen = visits.by_patient(raw("visits"))
    rows = []
    for patient in raw("patients"):
        visit = anchor(seen[patient["patient_id"]], patient["start_date"])
        if visit is None:
            continue
        waited = (date.fromisoformat(patient["start_date"]) - date.fromisoformat(visit["visit_date"])).days
        risk = min(0.9, 0.05 + 0.006 * waited + 0.004 * (int(patient["age"]) - 45))
        rows.append({"patient_id": patient["patient_id"], "days_waited": waited, "risk": round(risk, 3)})
    return rows
