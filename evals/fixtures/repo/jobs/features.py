"""One row of model features for each patient."""
from lib import labs, visits
from lib.tables import raw


def run(job, tables):
    seen = visits.by_patient(raw("visits"))
    glucose = labs.latest(raw("labs"), "glucose")
    rows = []
    for patient in raw("patients"):
        key = patient["patient_id"]
        baseline = visits.baseline_visit(seen[key], patient["start_date"])
        if baseline is None:
            continue
        rows.append({
            "patient_id": key, "study": patient["study"], "site": patient["site"], "age": patient["age"],
            "score_a": baseline["score_a"], "score_b": baseline["score_b"],
            "glucose": glucose[key]["value"] if key in glucose else "",
        })
    return rows
